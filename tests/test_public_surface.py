import dataclasses

import pytest
from rest_framework import serializers

import drf_field_cost
from drf_field_cost import FieldStat, ProfileResult, profile
from tests.sample.models import Category, Product


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ["name", "price"]


@pytest.mark.django_db
def test_package_exports_match_all():
    assert drf_field_cost.__all__ == ["FieldStat", "ProfileResult", "profile"]
    assert profile is drf_field_cost.profile
    assert ProfileResult is drf_field_cost.ProfileResult
    assert FieldStat is drf_field_cost.FieldStat


@pytest.mark.django_db
def test_fields_are_frozen_field_stats_without_sql():
    category = Category.objects.create(name="mugs")
    product = Product.objects.create(name="cup", price="1.00", category=category)

    with profile(ProductSerializer, product) as result:
        result.data

    row = result.fields["name"]
    assert isinstance(row, FieldStat)
    assert not hasattr(row, "sql")
    assert not hasattr(row, "inclusive_seconds")
    assert row.inclusive_ms >= 0
    assert row.exclusive_ms >= 0

    with pytest.raises(dataclasses.FrozenInstanceError):
        row.queries = 99  # type: ignore[misc]

    first = result.fields["name"].queries
    try:
        object.__setattr__(row, "queries", 99)
    except Exception:
        pass
    assert result.fields["name"].queries == first
