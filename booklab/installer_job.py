"""Tie a Windows install subprocess tree to the lifetime of its parent handle."""
import ctypes
from ctypes import wintypes as w


class BasicLimits(ctypes.Structure):
    _fields_=[("process_time",ctypes.c_longlong),("job_time",ctypes.c_longlong),("flags",w.DWORD),
              ("working_min",ctypes.c_size_t),("working_max",ctypes.c_size_t),("active",w.DWORD),
              ("affinity",ctypes.c_size_t),("priority",w.DWORD),("scheduling",w.DWORD)]


class Limits(ctypes.Structure):
    _fields_=[("basic",BasicLimits),("io",ctypes.c_ulonglong*6),
              ("process_memory",ctypes.c_size_t),("job_memory",ctypes.c_size_t),
              ("peak_process",ctypes.c_size_t),("peak_job",ctypes.c_size_t)]


def contain(process):
    k=ctypes.WinDLL("kernel32",use_last_error=True)
    for name,args,result in [
        ("CreateJobObjectW",[w.LPVOID,w.LPCWSTR],w.HANDLE),
        ("SetInformationJobObject",[w.HANDLE,ctypes.c_int,w.LPVOID,w.DWORD],w.BOOL),
        ("AssignProcessToJobObject",[w.HANDLE,w.HANDLE],w.BOOL),
        ("CloseHandle",[w.HANDLE],w.BOOL),
    ]:
        fn=getattr(k,name);fn.argtypes=args;fn.restype=result
    handle=k.CreateJobObjectW(None,None)
    if not handle:raise ctypes.WinError(ctypes.get_last_error())
    limits=Limits();limits.basic.flags=0x2000
    try:
        if not k.SetInformationJobObject(handle,9,ctypes.byref(limits),ctypes.sizeof(limits)):
            raise ctypes.WinError(ctypes.get_last_error())
        if not k.AssignProcessToJobObject(handle,int(process._handle)) and process.poll() is None:
            raise ctypes.WinError(ctypes.get_last_error())
    except BaseException:
        k.CloseHandle(handle);raise
    return lambda:k.CloseHandle(handle)
