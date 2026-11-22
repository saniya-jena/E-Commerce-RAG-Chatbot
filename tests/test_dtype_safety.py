import unittest
from pathlib import Path

import pandas as pd

from scripts.preprocess_data import load_datasets, preprocess_order_data, preprocess_product_data
from src.api.service import get_service


ROOT = Path(__file__).resolve().parents[1]


class DtypeSafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.products, cls.orders = load_datasets(
            ROOT / 'data' / 'raw' / 'Product_Information_Dataset.csv',
            ROOT / 'data' / 'raw' / 'Order_Data_Dataset.csv',
        )

    def test_text_nulls_do_not_change_numeric_dtypes(self):
        self.assertTrue(pd.api.types.is_numeric_dtype(self.products['price']))
        self.assertTrue(pd.api.types.is_numeric_dtype(self.products['average_rating']))
        self.assertTrue(pd.api.types.is_numeric_dtype(self.orders['Sales']))
        self.assertTrue(pd.api.types.is_numeric_dtype(self.orders['Shipping_Cost']))

    def test_preprocessing_preserves_numeric_columns(self):
        products = preprocess_product_data(self.products.copy())
        orders = preprocess_order_data(self.orders.copy())
        for column in ('Price', 'Rating'):
            self.assertTrue(pd.api.types.is_numeric_dtype(products[column]))
        for column in ('Customer_Id', 'Sales', 'Shipping_Cost'):
            self.assertTrue(pd.api.types.is_numeric_dtype(orders[column]))

    def test_real_data_semantic_and_order_retrieval(self):
        service = get_service()
        best_match = service.semantic_search('guitar strings', None, None, None, 'relevance', 'desc', 5)
        self.assertTrue(best_match)
        self.assertTrue(all('Similarity' in item for item in best_match))
        self.assertEqual([item['Similarity'] for item in best_match], sorted((item['Similarity'] for item in best_match), reverse=True))
        for sort_by in ('price', 'rating', 'title'):
            self.assertTrue(service.semantic_search('guitar strings', None, None, None, sort_by, 'asc', 5))
        customer_id = int(service.orders.iloc[0]['Customer_Id'])
        self.assertTrue(service.orders_to_records(service.orders[service.orders['Customer_Id'] == customer_id].head(1)))
        self.assertTrue(service.orders_to_records(service.orders[service.orders['Order_Priority'].str.casefold() == 'high'].head(1)))


if __name__ == '__main__':
    unittest.main()
