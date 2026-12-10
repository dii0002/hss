"""Windows-та Python іске қосқышымен бірге еншілес процестерді де тоқтатады."""
import os,subprocess,time

class ProcessGroup:
    def __init__(self):
        self.children=[];self.handle=None
        if os.name=='nt':
            import ctypes
            from ctypes import wintypes
            self.kernel=ctypes.WinDLL('kernel32',use_last_error=True)
            self.kernel.CreateJobObjectW.argtypes=[wintypes.LPVOID,wintypes.LPCWSTR];self.kernel.CreateJobObjectW.restype=wintypes.HANDLE
            self.kernel.AssignProcessToJobObject.argtypes=[wintypes.HANDLE,wintypes.HANDLE]
            self.kernel.TerminateJobObject.argtypes=[wintypes.HANDLE,wintypes.UINT]
            self.kernel.QueryInformationJobObject.argtypes=[wintypes.HANDLE,wintypes.INT,wintypes.LPVOID,wintypes.DWORD,wintypes.LPVOID]
            self.kernel.CloseHandle.argtypes=[wintypes.HANDLE]
            self.handle=self.kernel.CreateJobObjectW(None,None)
            if not self.handle:raise ctypes.WinError(ctypes.get_last_error())

    def start(self,args,**kwargs):
        process=subprocess.Popen(args,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0,**kwargs)
        self.children.append(process)
        if self.handle:
            import ctypes
            if not self.kernel.AssignProcessToJobObject(self.handle,int(process._handle)):
                process.terminate();raise ctypes.WinError(ctypes.get_last_error())
        return process

    def close(self):
        if self.handle:
            import ctypes
            from ctypes import wintypes
            class Accounting(ctypes.Structure):
                _fields_=[('times',ctypes.c_longlong*4),('faults',wintypes.DWORD),('total',wintypes.DWORD),('active',wintypes.DWORD),('terminated',wintypes.DWORD)]
            self.kernel.TerminateJobObject(self.handle,0)
            # Termination is asynchronous: wait until every descendant releases its files.
            deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                info=Accounting()
                if not self.kernel.QueryInformationJobObject(self.handle,1,ctypes.byref(info),ctypes.sizeof(info),None):raise ctypes.WinError(ctypes.get_last_error())
                if not info.active:break
                time.sleep(.1)
            else:raise RuntimeError('Child processes did not stop in time')
            self.kernel.CloseHandle(self.handle);self.handle=None
        else:
            for process in self.children:
                if process.poll() is None:process.terminate()
        for process in self.children:process.wait(timeout=15)
