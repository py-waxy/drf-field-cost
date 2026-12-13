import pytest
from rest_framework import serializers

from drf_field_cost import profile
from tests.sample.models import Category, Product, Stock


class ProductSerializer(serializers.ModelSerializer):
    stocked = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ["name", "stocked"]

    def get_stocked(self, obj):
        return obj.stock_rows.count()


@pytest.fixture
def product(db):
    category = Category.objects.create(name="mugs")
    row = Product.objects.create(name="cup", category=category)
    Stock.objects.create(product=row, quantity=1)
    return row


@pytest.mark.django_db
def test_budget_passes_at_the_limit_and_fails_over_it(product):
    with profile(ProductSerializer, product) as result:
        result.data
        queries = result.query_total
        payload = result.payload_bytes
        elapsed = result.serialization_ms

    result.assert_budget(
        queries=queries,
        serialization_ms=elapsed,
        payload_bytes=payload,
    )
    with pytest.raises(AssertionError):
        result.assert_budget(queries=queries - 1)
    with pytest.raises(AssertionError):
        result.assert_budget(payload_bytes=payload - 1)


@pytest.mark.django_db
def test_field_budget(product):
    with profile(ProductSerializer, product) as result:
        result.data

    result.assert_field_budget("stocked", queries=1)
    with pytest.raises(AssertionError):
        result.assert_field_budget("stocked", queries=0)
