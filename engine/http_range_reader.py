"""Seekable read-only HTTPS range stream for numerical COG reads.

Uses the host's verified TLS trust, refuses unbounded/non-range responses and keeps
only a small in-memory cache. No credential or signed URL is written to disk.
"""
import io
import re
from collections import OrderedDict
from urllib.request import Request,urlopen

class HTTPRangeReader(io.RawIOBase):
    def __init__(self,url,block_size=262144,cache_blocks=8,opener=urlopen):
        self.url=url;self.block_size=block_size;self.cache_blocks=cache_blocks;self.opener=opener
        self.pos=0;self.cache=OrderedDict();self.length=None;self.bytes_read=0
        self.validator=None;self.validator_header=None
        self._range(0,0)

    def _range(self,start,end):
        headers={"Range":f"bytes={start}-{end}","Accept-Encoding":"identity"}
        if self.validator:headers["If-Range"]=self.validator
        with self.opener(Request(self.url,headers=headers),timeout=60) as r:
            match=re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)",r.headers.get("Content-Range",""))
            if r.status!=206 or not match:raise OSError("Provider did not honor byte range")
            lo,hi,total=map(int,match.groups())
            if lo!=start or hi!=min(end,total-1) or self.length not in (None,total):
                raise OSError("Inconsistent HTTP range response")
            if self.length is None:
                self.length=total
                etag=r.headers.get("ETag")
                if etag and not etag.startswith("W/"):
                    self.validator,self.validator_header=etag,"ETag"
                elif r.headers.get("Last-Modified"):
                    self.validator,self.validator_header=r.headers["Last-Modified"],"Last-Modified"
            elif self.validator and r.headers.get(self.validator_header)!=self.validator:
                raise OSError("Remote asset changed during read")
            data=r.read(hi-lo+2)
            if len(data)!=hi-lo+1:raise OSError("Incomplete or excessive HTTP range")
            self.bytes_read+=len(data)
            return data

    def readable(self):return True
    def seekable(self):return True
    def tell(self):return self.pos
    def seek(self,offset,whence=io.SEEK_SET):
        if whence==io.SEEK_SET:new=offset
        elif whence==io.SEEK_CUR:new=self.pos+offset
        elif whence==io.SEEK_END:new=self.length+offset
        else:raise ValueError("Invalid whence")
        if new<0:raise ValueError("Negative seek")
        self.pos=new;return self.pos

    def read(self,size=-1):
        if self.closed:raise ValueError("Closed range stream")
        if size is None or size<0:raise OSError("Unbounded remote reads disabled")
        end=min(self.length,self.pos+size)
        chunks=[]
        while self.pos<end:
            index=self.pos//self.block_size
            if index not in self.cache:
                lo=index*self.block_size
                self.cache[index]=self._range(lo,min(lo+self.block_size,self.length)-1)
                while len(self.cache)>self.cache_blocks:self.cache.popitem(last=False)
            self.cache.move_to_end(index)
            block=self.cache[index];offset=self.pos%self.block_size
            count=min(len(block)-offset,end-self.pos)
            chunks.append(block[offset:offset+count]);self.pos+=count
        return b"".join(chunks)

    def readinto(self,b):
        data=self.read(len(b));b[:len(data)]=data;return len(data)

    def size(self):return self.length
