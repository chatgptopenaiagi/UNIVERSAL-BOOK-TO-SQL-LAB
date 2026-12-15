"""Extract the pinned Calibre portable resource as data, without executing the installer."""
import ctypes
import lzma
import zlib
from pathlib import Path
from .installer_io import checked


def calibre_zip(artifact, scratch, cancel):
    from ctypes import wintypes as w
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    for name, result, args in [
        ("LoadLibraryExW",w.HMODULE,[w.LPCWSTR,w.HANDLE,w.DWORD]),
        ("FindResourceW",w.HANDLE,[w.HMODULE,w.LPCWSTR,w.LPCWSTR]),
        ("SizeofResource",w.DWORD,[w.HMODULE,w.HANDLE]),
        ("LoadResource",w.HANDLE,[w.HMODULE,w.HANDLE]),
        ("LockResource",ctypes.c_void_p,[w.HANDLE]),
        ("FreeLibrary",w.BOOL,[w.HMODULE]),
    ]:
        fn=getattr(k,name); fn.restype=result; fn.argtypes=args
    module=k.LoadLibraryExW(str(artifact),None,2)
    if not module:
        raise ctypes.WinError(ctypes.get_last_error())
    out=Path(scratch)/"calibre.zip"
    try:
        resource=k.FindResourceW(module,"extra","extra")
        size=k.SizeofResource(module,resource)
        ptr=k.LockResource(k.LoadResource(module,resource))
        if not ptr or size<26 or ctypes.string_at(ptr,5) not in (b"LZIP\x00",b"LZIP\x01"):
            raise ValueError(f"Unknown Calibre resource; size={size} header={ctypes.string_at(ptr,8).hex() if ptr else None}")
        trailer=12 if ctypes.string_at(ptr+4,1)==bytes([0]) else 20
        code=ctypes.string_at(ptr+5,1)[0]
        base=1<<(code&31)
        window=base-(base//16)*(code>>5)
        if not 4096<=window<=128*1024**2:
            raise ValueError("Unsupported LZIP dictionary")
        decoder=lzma.LZMADecompressor(format=lzma.FORMAT_RAW,filters=[{"id":lzma.FILTER_LZMA1,"dict_size":window}])
        crc=0
        with out.open("xb") as file:
            for start in range(6,size-trailer,256*1024):
                checked(cancel)
                data=decoder.decompress(ctypes.string_at(ptr+start,min(256*1024,size-trailer-start)),max_length=4*1024**2)
                while True:
                    checked(cancel)
                    if file.tell()+len(data)>3*1024**3:
                        raise ValueError("Portable image exceeds extraction limit")
                    file.write(data); crc=zlib.crc32(data,crc)
                    if decoder.eof or decoder.needs_input:break
                    data=decoder.decompress(b"",max_length=4*1024**2)
            tail=ctypes.string_at(ptr+size-trailer,trailer)
            if not decoder.eof or int.from_bytes(tail[:4],"little")!=crc or int.from_bytes(tail[4:12],"little")!=file.tell():
                raise ValueError("Invalid Calibre LZIP payload")
        return out
    finally:
        k.FreeLibrary(module)
