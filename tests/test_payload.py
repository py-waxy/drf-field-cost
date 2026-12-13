from decimal import Decimal

import pytest
from rest_framework import serializers
from rest_framework.renderers import JSONRenderer

from drf_field_cost import profile
from tests.sample.models import Category, Product


class SizedSerializer(serializers.ModelSerializer):
    description = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ["name", "price", "description"]

    def get_description(self, obj):
        return "x" * 400


class CategorySerializer(serializers.ModelSerializer):
    label = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ["name", "label"]

    def get_label(self, obj):
        return "y" * 80


class NestedSerializer(serializers.ModelSerializer):
    category = CategorySerializer()

    class Meta:
        model = Product
        fields = ["name", "category"]


@pytest.mark.django_db
def test_large_field_is_bigger_and_sizes_sum_to_the_payload():
    category = Category.objects.create(name="mugs")
    product = Product.objects.create(
        name="cup",
        category=category,
        price=Decimal("1.50"),
    )

    with profile(SizedSerializer, product) as result:
        data = result.data

    description = result.fields["description"].payload_bytes
    name = result.fields["name"].payload_bytes
    assert description > name
    price = result.fields["price"].payload_bytes
    assert price == len(JSONRenderer().render(data["price"]))
    accounted = sum(row.payload_bytes for row in result.fields.values())
    assert accounted + result.structural_overhead == result.payload_bytes
    assert result.payload_bytes == len(JSONRenderer().render(data))


@pytest.mark.django_db
def test_nested_exclusive_size_omits_children():
    category = Category.objects.create(name="mugs")
    product = Product.objects.create(name="cup", category=category)

    with profile(NestedSerializer, product) as result:
        data = result.data

    nested = result.fields["category"].payload_bytes
    children = (
        result.fields["category.name"].payload_bytes
        + result.fields["category.label"].payload_bytes
    )
    assert nested + children == len(JSONRenderer().render(data["category"]))
    label = result.fields["category.label"].payload_bytes
    assert label > result.fields["name"].payload_bytes
