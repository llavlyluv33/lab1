import io
import asyncio
import unittest
from contextlib import redirect_stdout
from decorators_async import (
    logger, retry, class_logger, call_limiter,
    async_task_one, async_task_two, run_both
)


# Задание 1
class TestFunctionLogger(unittest.TestCase):
    def test_logger_outputs(self):
        @logger
        def add(a, b=0): return a + b

        buf = io.StringIO()
        with redirect_stdout(buf):
            r = add(2, b=3)
        s = buf.getvalue()
        self.assertEqual(r, 5)
        self.assertIn("[logger] call add args=(2,)", s)
        self.assertIn("kwargs={'b': 3}", s)
        self.assertRegex(s, r"\[logger] done add -> 5 in \d+\.\d{2} ms")


# Задание 2
class TestRetry(unittest.TestCase):
    def test_retry_success(self):
        n = {"v": 0}

        @retry(attempts=3, delay=0.01)
        def f():
            n["v"] += 1
            if n["v"] < 3:
                raise ValueError("x")
            return "ok"

        buf = io.StringIO()
        with redirect_stdout(buf):
            r = f()
        self.assertEqual(r, "ok")
        ss = buf.getvalue()
        self.assertIn("attempt 1/3", ss)
        self.assertIn("attempt 2/3", ss)
        self.assertIn("attempt 3/3", ss)

    def test_retry_raises(self):
        @retry(attempts=2, delay=0.01, exceptions=(KeyError,))
        def g():
            raise KeyError("nope")

        with self.assertRaises(KeyError):
            g()


# Задание 3
class TestClassLogger(unittest.TestCase):
    def test_magic_flag(self):
        @class_logger(show_magic_methods=True, show_result=False)
        class C1:
            def __init__(self, x): self.x = x

            def inc(self): self.x += 1; return self.x

            def __str__(self): return f"C1({self.x})"

        buf = io.StringIO()
        with redirect_stdout(buf):
            c = C1(1)
            str(c)
            c.inc()
        out = buf.getvalue()
        self.assertIn("[class-logger] C1.__init__", out)
        self.assertIn("[class-logger] C1.__str__", out)
        self.assertIn("[class-logger] C1.inc", out)

        @class_logger(show_magic_methods=False)
        class C2:
            def __init__(self): pass

            def __str__(self): return "hi"

        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            c2 = C2()
            str(c2)
        out2 = buf2.getvalue()
        self.assertIn("C2.__init__", out2)
        self.assertNotIn("C2.__str__", out2)


# Задание 4
class TestCallLimiter(unittest.TestCase):
    def test_limits(self):
        @call_limiter(2)
        class L:
            def m(self): return "m"

            @staticmethod
            def s(): return "s"

            @classmethod
            def c(cls): return "c"

        l = L()
        self.assertEqual(l.m(), "m")
        self.assertEqual(l.m(), "m")
        with self.assertRaises(RuntimeError):
            l.m()
        self.assertEqual(L.s(), "s")
        self.assertEqual(L.s(), "s")
        with self.assertRaises(RuntimeError):
            L.s()
        self.assertEqual(L.c(), "c")
        self.assertEqual(L.c(), "c")
        with self.assertRaises(RuntimeError):
            L.c()


# Задание 5
class TestAsyncTasks(unittest.TestCase):
    def test_async_prints(self):
        buf = io.StringIO()

        async def run():
            with redirect_stdout(buf):
                await run_both()

        asyncio.run(run())
        out = buf.getvalue()
        for msg in (
                "[async1] step 1",
                "[async1] step 2",
                "[async1] step 3",
                "[async2] step 1",
                "[async2] step 2",
                "[async2] step 3",
                "[async2] step 4",
        ):
            self.assertIn(msg, out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
