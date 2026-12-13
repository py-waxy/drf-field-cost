import json

import pytest
from rest_framework import serializers

from drf_field_cost import profile
from tests.sample.models import Category, Product, Stock


class ProductSerializer(serializers.ModelSerializer):
    stocked = serializers.SerializerMethodField()
    description = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ["name", "stocked", "description"]

    def get_stocked(self, obj):
        return obj.stock_rows.count()

    def get_description(self, obj):
        return "x" * 500


@pytest.mark.django_db
def test_report_names_query_leader_and_payload_leader():
    category = Category.objects.create(name="mugs")
    product = Product.objects.create(name="cup", category=category)
    Stock.objects.create(product=product, quantity=1)

    with profile(ProductSerializer, product) as result:
        text = result.render()
        payload = json.loads(result.to_json())

    assert "stocked accounts for the most queries." in text
    assert "description accounts for the most payload." in text
    assert "precise" not in text
    paths = {row["path"] for row in payload["fields"]}
    assert "stocked" in paths
    assert payload["unattributed_queries"] == result.unattributed_queries
    assert payload["payload_bytes"] == result.payload_bytes
