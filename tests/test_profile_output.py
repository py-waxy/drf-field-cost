import pytest
from rest_framework import serializers

from drf_field_cost import profile
from tests.sample.models import Category, Product


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ["id", "name"]


class BoomSerializer(serializers.Serializer):
    bad = serializers.SerializerMethodField()

    def get_bad(self, obj):
        raise RuntimeError("boom")


@pytest.mark.django_db
def test_profile_data_matches_an_unprofiled_serializer():
    category = Category.objects.create(name="mugs")
    product = Product.objects.create(name="cup", category=category)

    expected = ProductSerializer(product).data
    with profile(ProductSerializer, product) as result:
        data = result.data

    assert data == expected


@pytest.mark.django_db
def test_profile_many_matches_an_unprofiled_list():
    category = Category.objects.create(name="mugs")
    Product.objects.create(name="cup", category=category)
    Product.objects.create(name="bowl", category=category)
    products = list(Product.objects.order_by("name"))

    expected = ProductSerializer(products, many=True).data
    with profile(ProductSerializer, products, many=True) as result:
        data = result.data

    assert data == expected


@pytest.mark.django_db
def test_field_exception_propagates():
    category = Category.objects.create(name="mugs")
    product = Product.objects.create(name="cup", category=category)

    with pytest.raises(RuntimeError, match="boom"):
        with profile(BoomSerializer, product) as result:
            result.data
