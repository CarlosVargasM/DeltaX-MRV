"""Regression tests for the no-full-image policy; fake range source, no secrets."""
import io
import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from step13_native_b02_sample import PartialAsset

class FakeS3:
    def __init__(self,body,ignore_range=False):
        self.body=body;self.ignore_range=ignore_range;self.calls=[]
    def get_object(self,**kwargs):
        self.calls.append(kwargs)
        a,b=map(int,kwargs["Range"][6:].split("-"))
        return {"Body":io.BytesIO(self.body[a:b+1]),"ContentRange":f"bytes {a}-{b}/{len(self.body)}",
                "ResponseMetadata":{"HTTPStatusCode":200 if self.ignore_range else 206}}

class TestPartial(unittest.TestCase):
    def test_read_seeks_and_limit(self):
        s=FakeS3(b"0123456789")
        a=PartialAsset(s,"bucket","band.jp2",{"ContentLength":10,"ETag":'"version"'})
        with a.open("band.jp2") as f:
            self.assertEqual(f.read(2),b"01")
            f.seek(6)
            self.assertEqual(f.read(3),b"678")
            self.assertEqual(f.tell(),9)
            f.seek(0)
            with self.assertRaises(RuntimeError):f.read()
            self.assertEqual(a.transferred,5)
        self.assertEqual(len(s.calls),2)
        self.assertTrue(all(c["IfMatch"]=='"version"' for c in s.calls))
    def test_reject_non_range_response(self):
        s=FakeS3(b"0123456789",True)
        a=PartialAsset(s,"bucket","band.jp2",{"ContentLength":10,"ETag":'"version"'})
        with a.open("band.jp2") as f:
            with self.assertRaises(RuntimeError):f.read(2)
        self.assertEqual(a.transferred,0)
    def test_no_complete_band_across_multiple_reads(self):
        s=FakeS3(b"0123456789")
        a=PartialAsset(s,"bucket","band.jp2",{"ContentLength":10,"ETag":'"version"'})
        with a.open("band.jp2") as f:
            f.read(5)
            with self.assertRaises(RuntimeError):f.read(5)
        self.assertEqual(len(s.calls),1)

if __name__=="__main__":unittest.main()
