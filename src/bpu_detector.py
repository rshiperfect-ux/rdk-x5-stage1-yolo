"""Reusable wrapper around the verified D-Robotics Stage 1 YOLO sample.

The tensor/postprocessing definitions are reused from yolo_camera_evidence.py,
which retains the upstream Apache-2.0 copyright and license notice.
Only one worker may call this detector: the native postprocessor is stateful.
"""
import ctypes
import json
import time

import cv2
import yolo_camera_evidence as sample


class BpuDetector:
    def __init__(self, model_path, threshold=0.4):
        self.model = sample.dnn.load(model_path)[0]
        self.height, self.width = sample.get_hw(self.model.inputs[0].properties)
        self.threshold = threshold

    def detect(self, frame):
        resized = cv2.resize(frame, (self.width, self.height), interpolation=cv2.INTER_AREA)
        nv12 = sample.bgr2nv12_opencv(resized)
        begin = time.perf_counter()
        outputs = self.model.forward(nv12)
        inference_ms = (time.perf_counter() - begin) * 1000
        info = sample.Yolov5PostProcessInfo_t()
        info.height, info.width = self.height, self.width
        info.ori_height, info.ori_width = frame.shape[:2]
        info.score_threshold, info.nms_threshold = self.threshold, 0.45
        info.nms_top_k, info.is_pad_resize = 20, 0
        tensors = (sample.hbDNNTensor_t * len(outputs))()
        # Keep the NumPy owners alive explicitly through native postprocessing.
        # data_as() followed by cast()/Structure assignment can retain the arrays
        # in ctypes ownership cycles, delaying large buffer reclamation until GC.
        buffers = [output.buffer for output in outputs]
        scales = [output.properties.scale_data for output in outputs]
        for i, output in enumerate(outputs):
            tensor = tensors[i]
            tensor.properties.tensorLayout = sample.get_TensorLayout(output.properties.layout)
            if len(scales[i]) == 0:
                tensor.properties.quantiType = 0
            else:
                tensor.properties.quantiType = 2
                tensor.properties.scale.scaleData = ctypes.cast(
                    int(scales[i].ctypes.data), ctypes.POINTER(ctypes.c_float))
            tensor.sysMem[0].virAddr = int(buffers[i].ctypes.data)
            for j, size in enumerate(output.properties.shape):
                tensor.properties.validShape.dimensionSize[j] = size
            sample.libpostprocess.Yolov5doProcess(tensor, ctypes.pointer(info), i)
        raw = sample.get_Postprocess_result(ctypes.pointer(info))
        if raw is None:
            raise RuntimeError("YOLO native postprocessor returned no result")
        decoded = raw.decode("utf-8")
        start = decoded.find("[")
        if start < 0:
            raise RuntimeError("YOLO result has no JSON detection array")
        return json.loads(decoded[start:]), inference_ms
