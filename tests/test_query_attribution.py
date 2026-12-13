import pytest
from django.db import reset_queries
from rest_framework import serializers

from drf_field_cost import profile
from tests.sample.models import Category, Product, Stock

calls = {"stocked": 0}


class StockedSerializer(serializers.ModelSerializer):
    stocked = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ["id", "name", "stocked"]

    def get_stocked(self, obj):
        calls["stocked"] += 1
        return obj.stock_rows.count()


class CategorySerializer(serializers.ModelSerializer):
    product_total = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ["id", "product_total"]

    def get_product_total(self, obj):
        return obj.products.count()


class NestedProductSerializer(serializers.ModelSerializer):
    category = CategorySerializer()

    class Meta:
        model = Product
        fields = ["id", "category"]


@pytest.fixture(autouse=True)
def _reset_call_count():
    calls["stocked"] = 0
    yield


@pytest.mark.django_db
def test_method_field_owns_one_query_per_row():
    category = Category.objects.create(name="mugs")
    products = [
        Product.objects.create(name="cup", category=category),
        Product.objects.create(name="bowl", category=category),
    ]
    for product in products:
        Stock.objects.create(product=product, quantity=1)
    rows = list(Product.objects.order_by("id"))

    with profile(StockedSerializer, rows, many=True) as result:
        result.data
        again = result.data

    assert result.fields["stocked"].queries == 2
    assert result.query_total == result.fields["stocked"].queries
    assert calls["stocked"] == 2
    assert again == result.data


@pytest.mark.django_db
def test_nested_query_is_not_added_to_the_parent():
    category = Category.objects.create(name="mugs")
    product = Product.objects.select_related("category").get(
        pk=Product.objects.create(name="cup", category=category).pk
    )

    with profile(NestedProductSerializer, product) as result:
        result.data

    assert result.fields["category.product_total"].queries == 1
    assert result.fields["category"].queries == 0
    assert result.query_total == 1


@pytest.mark.django_db
def test_query_before_profile_is_not_charged_to_a_field():
    category = Category.objects.create(name="mugs")
    product = Product.objects.create(name="cup", category=category)
    reset_queries()
    Category.objects.count()

    with profile(StockedSerializer, product) as result:
        result.data

    assert result.unattributed_queries == 0
    assert result.fields["name"].queries == 0
    assert result.fields["stocked"].queries == 1


@pytest.mark.django_db
def test_queryset_fetch_during_profile_is_unattributed():
    category = Category.objects.create(name="mugs")
    product = Product.objects.create(name="cup", category=category)
    Stock.objects.create(product=product, quantity=1)
    queryset = Product.objects.all()

    with profile(StockedSerializer, queryset, many=True) as result:
        result.data

    assert result.unattributed_queries == 1
    assert result.fields["stocked"].queries == 1
    assert result.query_total == 2
