"""Native input owners must survive the call and be released without a GC cycle."""
import ctypes
import gc
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import weakref

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import bpu_detector


class NativeBufferOwnershipTests(unittest.TestCase):
    def test_float_and_quantized_temporary_arrays_have_bounded_lifetimes(self):
        owners, calls = [], []
        def temporary(values, dtype):
            value = np.asarray(values, dtype=dtype).copy()
            owners.append(weakref.ref(value))
            return value

        class Output:
            def __init__(self, quantized):
                self.quantized = quantized

            @property
            def buffer(self):
                return temporary([7] * 4 if self.quantized else [1.25] * 4,
                                 np.int32 if self.quantized else np.float32)

            @property
            def properties(self):
                return SimpleNamespace(layout="NHWC", shape=[1, 2, 2, 1],
                                       scale_data=temporary([.5] if self.quantized else [], np.float32))

        detector = bpu_detector.BpuDetector.__new__(bpu_detector.BpuDetector)
        detector.height = detector.width = 2
        detector.threshold = .4
        detector.model = SimpleNamespace(forward=lambda frame: [Output(False), Output(True)])

        def native_call(tensor, info, index):
            # A collection during the native-call boundary must not invalidate
            # either the float buffer or the quantized buffer/scale owners.
            gc.collect()
            pointer_type = ctypes.c_float if index == 0 else ctypes.c_int32
            data = ctypes.cast(tensor.sysMem[0].virAddr, ctypes.POINTER(pointer_type))
            self.assertEqual([data[i] for i in range(4)], [1.25] * 4 if index == 0 else [7] * 4)
            if index == 1:
                self.assertAlmostEqual(tensor.properties.scale.scaleData[0], .5)
            calls.append(index)

        enabled = gc.isenabled()
        gc.disable()
        try:
            with patch.object(bpu_detector.sample, "libpostprocess",
                              SimpleNamespace(Yolov5doProcess=native_call)), \
                    patch.object(bpu_detector.sample, "get_Postprocess_result",
                                 lambda info: b"result: []"):
                result, _ = detector.detect(np.zeros((4, 4, 3), dtype=np.uint8))
            self.assertEqual(result, [])
            self.assertEqual(calls, [0, 1])
            self.assertTrue(owners)
            self.assertTrue(all(owner() is None for owner in owners),
                            "Temporary NumPy owners must be released before another GC cycle")
        finally:
            if enabled:
                gc.enable()
            gc.collect()


if __name__ == "__main__":
    unittest.main()
