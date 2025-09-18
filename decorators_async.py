import time
import asyncio
import functools


# Задание 1
def logger(func):
    @functools.wraps(func)
    def wrap(*a, **kw):
        t0 = time.perf_counter()
        print(f"[logger] call {func.__name__} args={a} kwargs={kw}")
        r = func(*a, **kw)
        dt = (time.perf_counter() - t0) * 1000
        print(f"[logger] done {func.__name__} -> {r!r} in {dt:.2f} ms")
        return r

    return wrap


# Задание 2

def retry(attempts, delay, exceptions=None):
    if attempts < 1:
        raise ValueError("attempts must be >= 1")
    exc = (Exception,) if exceptions is None else tuple(exceptions)

    def deco(f):
        @functools.wraps(f)
        def wrap(*a, **kw):
            last = None
            for i in range(1, attempts + 1):
                try:
                    print(f"[retry] attempt {i}/{attempts} for {f.__name__}")
                    return f(*a, **kw)
                except exc as e:
                    last = e
                    if i == attempts:
                        print(f"[retry] failed after {attempts} attempts: {e!r}")
                        raise
                    print(f"[retry] error: {e!r}; retrying in {delay}s ...")
                    time.sleep(delay)
            raise last

        return wrap

    return deco


def _wrap_cls(func, owner, show_result):
    @functools.wraps(func)
    def wrap(*a, **kw):
        t0 = time.perf_counter()
        print(f"[class-logger] {owner}.{func.__name__} args={a} kwargs={kw}")
        r = func(*a, **kw)
        dt = (time.perf_counter() - t0) * 1000
        if show_result:
            print(f"[class-logger] {owner}.{func.__name__} -> {r!r} in {dt:.2f} ms")
        else:
            print(f"[class-logger] {owner}.{func.__name__} in {dt:.2f} ms")
        return r

    return wrap


# Задание 3
def class_logger(*, show_magic_methods=True, show_result=True):
    def deco(cls):
        cname = cls.__name__

        def ok(name):
            m = name.startswith("__") and name.endswith("__")
            return show_magic_methods or not m

        for name, attr in list(vars(cls).items()):
            if not ok(name):
                continue
            if isinstance(attr, staticmethod):
                fn = attr.__func__
                setattr(cls, name, staticmethod(_wrap_cls(fn, cname, show_result)))
            elif isinstance(attr, classmethod):
                fn = attr.__func__
                setattr(cls, name, classmethod(_wrap_cls(fn, cname, show_result)))
            elif callable(attr):
                setattr(cls, name, _wrap_cls(attr, cname, show_result))
        return cls

    return deco


# Задание 4
def call_limiter(limit):
    if limit < 1:
        raise ValueError("limit must be >= 1")

    def deco(cls):
        cname = cls.__name__
        cls_bucket = f"__lim__{id(cls)}"

        def make_wrap(name, f, per_inst):
            key = f"__cnt__{name}"

            @functools.wraps(f)
            def wrap(*a, **kw):
                if per_inst:
                    self = a[0]
                    c = getattr(self, key, 0)
                    if c >= limit:
                        raise RuntimeError(f"Call limit reached for {cname}.{name} (limit={limit})")
                    setattr(self, key, c + 1)
                else:
                    d = getattr(cls, cls_bucket, {})
                    v = d.get(name, 0)
                    if v >= limit:
                        raise RuntimeError(f"Call limit reached for {cname}.{name} (limit={limit})")
                    d[name] = v + 1
                    setattr(cls, cls_bucket, d)
                return f(*a, **kw)

            return wrap

        for name, attr in list(vars(cls).items()):
            if isinstance(attr, staticmethod):
                fn = attr.__func__
                setattr(cls, name, staticmethod(make_wrap(name, fn, per_inst=False)))
            elif isinstance(attr, classmethod):
                fn = attr.__func__
                setattr(cls, name, classmethod(make_wrap(name, fn, per_inst=False)))
            elif callable(attr):
                setattr(cls, name, make_wrap(name, attr, per_inst=True))
        return cls

    return deco


# Задание 5
async def async_task_one():
    print("[async1] step 1")
    await asyncio.sleep(1)
    print("[async1] step 2")
    await asyncio.sleep(4)
    print("[async1] step 3")


async def async_task_two():
    print("[async2] step 1")
    await asyncio.sleep(3)
    print("[async2] step 2")
    await asyncio.sleep(1)
    print("[async2] step 3")
    await asyncio.sleep(1)
    print("[async2] step 4")


async def run_both():
    await asyncio.gather(async_task_one(), async_task_two())


if __name__ == "__main__":
    @logger
    @retry(attempts=3, delay=0.2)
    def may_fail(x):
        if x < 0:
            raise ValueError("bad x")
        return x * 2


    print(may_fail(2))
    try:
        print(may_fail(-1))
    except Exception as e:
        print("got:", e)


    @class_logger(show_magic_methods=False)
    @call_limiter(2)
    class Demo:
        def __init__(self, v): self.v = v

        def inc(self): self.v += 1; return self.v

        @staticmethod
        def ping(): return "pong"

        @classmethod
        def clsname(cls): return cls.__name__


    d = Demo(10)
    print(d.inc(), d.inc())
    try:
        print(d.inc())
    except RuntimeError as e:
        print("limit:", e)

    asyncio.run(run_both())
