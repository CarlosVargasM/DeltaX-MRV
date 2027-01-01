import sys
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
from sentinel_ndvi import discover, COLLECTION

class PaginationAudit(unittest.TestCase):
    def test_multiple_pages_and_duplicates(self):
        aoi={"type":"Polygon","coordinates":[[[0,0],[1,0],[1,1],[0,1],[0,0]]]}
        def item(i):
            return {"id":i,"collection":COLLECTION}
        pages=[{"features":[item("a"),item("b")],"links":[{"rel":"next","href":"https://example.org/next"}]},
               {"features":[item("b"),item("c")],"links":[]}]
        responses=[]
        for page in pages:
            response=Mock()
            response.json.return_value=page
            responses.append(response)
        with patch("sentinel_ndvi.requests.request",side_effect=responses) as request:
            result=discover(aoi,"2025-01-01","2025-01-31",limit=2)
        self.assertEqual([x["id"] for x in result],["a","b","c"])
        self.assertEqual(request.call_count,2)
        self.assertEqual(request.call_args_list[1].args[0],"GET")

if __name__=="__main__":
    unittest.main()
