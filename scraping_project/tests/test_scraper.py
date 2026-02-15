import unittest
from unittest.mock import patch, MagicMock
from scraping_project.scraper import search_agents, extract_info

class TestScraper(unittest.TestCase):

    @patch('scraping_project.scraper.search')
    def test_search_agents_fallback(self, mock_search):
        # Simulate google blocking by returning empty generator
        mock_search.return_value = iter([])

        results = search_agents('Melun')

        # Should return mock data
        self.assertTrue(len(results) > 0)
        self.assertEqual(results[0]['Ville'], 'Melun')
        self.assertEqual(results[0]['Reseau'], 'Indépendant')

    def test_extract_info_mock(self):
        # Test basic structure of extract_info return value on failure
        with patch('requests.get') as mock_get:
            mock_get.side_effect = Exception("Connection error")
            result = extract_info('http://fakeurl.com')
            self.assertIsNone(result)

if __name__ == '__main__':
    unittest.main()
