import time

import pytest
from rest_framework import serializers

from drf_field_cost import profile
from tests.sample.models import Category, Product


class CategorySerializer(serializers.ModelSerializer):
    slow = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ["name", "slow"]

    def get_slow(self, obj):
        time.sleep(0.05)
        return "done"


class ProductSerializer(serializers.ModelSerializer):
    category = CategorySerializer()

    class Meta:
        model = Product
        fields = ["name", "category"]


@pytest.mark.django_db
def test_parent_exclusive_time_excludes_the_child():
    category = Category.objects.create(name="mugs")
    product = Product.objects.select_related("category").get(
        pk=Product.objects.create(name="cup", category=category).pk
    )

    with profile(ProductSerializer, product) as result:
        result.data

    parent = result.fields["category"]
    child = result.fields["category.slow"]
    assert parent.inclusive_ms > parent.exclusive_ms
    assert child.inclusive_ms > 40
    assert not hasattr(parent, "query_seconds")
    assert not hasattr(parent, "inclusive_seconds")
