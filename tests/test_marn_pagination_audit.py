import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
import marn_vegetation as m

class MarnAudit(unittest.TestCase):
    def test_split_transfer_limit(self):
        def fake(url,params):
            if params.get("returnIdsOnly"):
                return {"objectIds":[1,2,3]}
            ids=params["objectIds"].split(",")
            if len(ids)>1:
                return {"exceededTransferLimit":True}
            return {"features":[{"properties":{"objectid":int(ids[0])}}]}
        m.polygons.cache_clear()
        try:
            with patch.object(m,"get",side_effect=fake),patch.dict(m.P,{"marn_max_polygons":"1","marn_batch_size":"3"}):
                result=m.polygons((0,0,1,1))
            self.assertEqual([f["properties"]["objectid"] for f in result],[1,2,3])
        finally:
            m.polygons.cache_clear()
