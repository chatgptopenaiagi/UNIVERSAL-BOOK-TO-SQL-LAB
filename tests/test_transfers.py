from io import BytesIO
import pytest
from booklab.transfers import download

class Response(BytesIO):
    def __init__(self,body,status,headers):
        super().__init__(body)
        self.status=status
        self.headers=headers

class Publisher:
    def __init__(self,responses):
        self.items=iter(responses)
        self.requests=[]
    def open(self,request,timeout):
        self.requests.append(dict(request.header_items()))
        return next(self.items)

@pytest.mark.parametrize("changed",[False,True])
def test_resume_or_restart(tmp_path,changed):
    original=b"abcdefgh"
    first=Response(original[:3],200,{"ETag":'"a"',"Content-Length":"8"})
    next_response=(Response(b"new copy",200,{"ETag":'"b"',"Content-Length":"8"}) if changed else
                   Response(original[3:],206,{"ETag":'"a"',"Content-Range":"bytes 3-7/8"}))
    server=Publisher([first,next_response]);out=tmp_path/"archive"
    args=(server,"https://ebible.org/fixture","sample",tmp_path,out)
    with pytest.raises(OSError):download(*args)
    assert not out.exists()
    assert download(*args)==(0 if changed else 3)
    assert out.read_bytes()==(b"new copy" if changed else original)
    assert server.requests[1]["Range"]=="bytes=3-" and server.requests[1]["If-range"]=='"a"'

def test_no_weak_validator_or_malformed_range(tmp_path):
    server=Publisher([Response(b"x",200,{"ETag":'W/"a"',"Content-Length":"4"}),
                      Response(b"full",200,{"Content-Length":"4"})])
    args=(server,"https://ebible.org/fixture","lab",tmp_path,tmp_path/"file")
    with pytest.raises(IOError):download(*args)
    assert download(*args)==0 and "Range" not in server.requests[1]
    bad=Publisher([Response(b"x",200,{"ETag":'"a"',"Content-Length":"4"}),
                   Response(b"abc",206,{"ETag":'"b"',"Content-Range":"bytes 1-3/4"})])
    args=(bad,"https://ebible.org/fixture","lab",tmp_path,tmp_path/"invalid")
    with pytest.raises(IOError):download(*args)
    with pytest.raises(ValueError):download(*args)
    assert not args[-1].exists()
