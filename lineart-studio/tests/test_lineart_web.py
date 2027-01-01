"""End-to-end tests for Line Art Studio's local HTTP server (no real user photos)."""

from __future__ import annotations

import base64
import http.client
import importlib.util
import io
import json
import sys
import threading
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib import error as urlerror
from urllib import request as urlrequest

import numpy as np
from PIL import Image, ImageDraw

TOOL_ROOT = Path(__file__).resolve().parents[1]
SERVER_FILE = TOOL_ROOT / "server" / "lineart_web_server.py"

_SPEC = importlib.util.spec_from_file_location("lineart_web_server_under_test", SERVER_FILE)
assert _SPEC is not None and _SPEC.loader is not None
server_module = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = server_module
_SPEC.loader.exec_module(server_module)


def demo_png() -> bytes:
    image = Image.new("RGB", (640, 480), "white")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((60, 70, 580, 410), radius=48, fill=(244, 112, 166), outline=(30, 24, 34), width=5)
    draw.line((320, 80, 320, 290), fill=(30, 24, 34), width=4)
    draw.rounded_rectangle((280, 125, 360, 235), radius=20, fill=(55, 55, 62), outline=(20, 20, 20), width=4)
    draw.ellipse((285, 320, 355, 390), outline=(25, 25, 25), width=4)
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()


class LineArtWebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.web = server_module.create_server(port=0)
        cls.thread = threading.Thread(
            target=cls.web.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
        )
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.web.server_port}"
        cls.demo = demo_png()
        response = cls._post(
            "/api/upload",
            {"filename": "demo.png", "data": base64.b64encode(cls.demo).decode("ascii")},
        )
        cls.demo_upload = json.loads(response.read().decode("utf-8"))

    @classmethod
    def tearDownClass(cls) -> None:
        cls.web.shutdown()
        cls.web.server_close()
        cls.thread.join(timeout=5)

    @classmethod
    def _request(cls, method: str, path: str, payload: dict | None = None, headers: dict | None = None):
        data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request_headers = {"Origin": cls.base_url}
        if payload is not None:
            request_headers["Content-Type"] = "application/json"
        request_headers.update(headers or {})
        request = urlrequest.Request(
            cls.base_url + path, data=data, headers=request_headers, method=method
        )
        return urlrequest.urlopen(request, timeout=60)

    @classmethod
    def _post(cls, path: str, payload: dict, headers: dict | None = None):
        return cls._request("POST", path, payload=payload, headers=headers)

    def assert_api_error(self, method: str, path: str, payload: dict | None, status: int, code: str, headers: dict | None = None) -> None:
        request_headers = {"Origin": self.base_url}
        if payload is not None:
            request_headers["Content-Type"] = "application/json"
        request_headers.update(headers or {})
        data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urlrequest.Request(self.base_url + path, data=data, headers=request_headers, method=method)
        with self.assertRaises(urlerror.HTTPError) as raised:
            urlrequest.urlopen(request, timeout=60)
        exc = raised.exception
        try:
            self.assertEqual(status, exc.code)
            body = json.loads(exc.read().decode("utf-8"))
            self.assertEqual(code, body.get("code"))
        finally:
            exc.close()

    def test_config_and_static_page(self) -> None:
        response = self._request("GET", "/api/config")
        with response:
            config = json.loads(response.read().decode("utf-8"))
        self.assertEqual(server_module.core.VERSION, config["version"])
        self.assertEqual(
            ["color_illustration", "color_render", "clean_lineart", "black_scan"],
            [preset["id"] for preset in config["presets"]],
        )
        self.assertEqual("color_illustration", config["default_preset"])
        self.assertIn("lineartization", config["software"])

        with self._request("GET", "/") as response:
            html = response.read().decode("utf-8")
            self.assertIn("text/html", response.headers.get("Content-Type", ""))
            self.assertIn("default-src 'self'", response.headers.get("Content-Security-Policy", ""))
            self.assertEqual("nosniff", response.headers.get("X-Content-Type-Options"))
        self.assertIn('id="dropZone"', html)
        self.assertIn('id="sourcePreview"', html)
        self.assertIn('id="resultPreview"', html)
        self.assertIn('id="downloadIco"', html)
        self.assertIn('id="resultWrap"', html)
        self.assertIn('id="annotationLayer"', html)
        self.assertIn('id="addAnnotationBtn"', html)
        self.assertIn('id="labelDialog"', html)
        with self._request("GET", "/app.js") as response:
            self.assertIn("javascript", response.headers.get("Content-Type", ""))
            app_js = response.read().decode("utf-8")
        self.assertIn("/api/process", app_js)
        self.assertIn("/api/export", app_js)
        request = urlrequest.Request(self.base_url + "/not-found", headers={"Origin": self.base_url})
        with self.assertRaises(urlerror.HTTPError) as raised:
            urlrequest.urlopen(request, timeout=60)
        self.assertEqual(404, raised.exception.code)
        self.assertIn("Not found", raised.exception.read().decode("utf-8"))
        raised.exception.close()
        self.assert_api_error("GET", "/api/unknown", None, 404, "not_found")

    def test_upload_process_and_downloads(self) -> None:
        self.assertEqual("PNG", self.demo_upload["format"])
        self.assertEqual((640, 480), (self.demo_upload["width"], self.demo_upload["height"]))
        image_id = self.demo_upload["image_id"]

        with self._post(
            "/api/process",
            {
                "image_id": image_id,
                "preset": "color_illustration",
                "options": {"upscale": 1, "trim": True, "padding": 16},
            },
        ) as response:
            result = json.loads(response.read().decode("utf-8"))
        self.assertIn("result_id", result)
        self.assertEqual(1, result["upscale"])
        self.assertGreater(result["width"], 0)
        self.assertGreater(result["height"], 0)
        self.assertLess(result["width"], 640)
        self.assertLess(result["height"], 480)
        self.assertIn("warnings", result)
        self.assertEqual("color_illustration", result["options"]["preset"])
        result_id = result["result_id"]

        with self._request("GET", result["preview_url"]) as response:
            self.assertIn("image/png", response.headers.get("Content-Type", ""))
            png = response.read()
        with Image.open(io.BytesIO(png)) as image:
            self.assertEqual("L", image.mode)

        with self._request("GET", f"/api/results/{result_id}/png?bg=transparent") as response:
            rpng = response.read()
        with Image.open(io.BytesIO(rpng)) as image:
            self.assertEqual("RGBA", image.mode)
            alphas = set(np.unique(np.asarray(image.getchannel("A"))).tolist())
            self.assertIn(0, alphas)
            self.assertIn(255, alphas)

        with self._request("GET", f"/api/results/{result_id}/svg?download=1") as response:
            svg = response.read().decode("utf-8")
            self.assertIn("image/svg+xml", response.headers.get("Content-Type", ""))
            self.assertIn("attachment", response.headers.get("Content-Disposition", ""))
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))
        self.assertIn("<path", svg)

        with self._request("GET", f"/api/results/{result_id}/ico?download=1&bg=transparent") as response:
            ico = response.read()
            self.assertIn("image/x-icon", response.headers.get("Content-Type", ""))
            self.assertIn(".ico", response.headers.get("Content-Disposition", ""))
        with Image.open(io.BytesIO(ico)) as image:
            self.assertEqual("ICO", image.format)
            self.assertIn((256, 256), set(image.info.get("sizes", [])))

        self.assert_api_error(
            "GET", f"/api/results/{result_id}/png?bg=green", None, 400, "invalid_background"
        )
        self.assert_api_error("GET", "/api/results/r_missing123/png", None, 404, "result_not_found")

    def test_annotation_export_formats(self) -> None:
        with self._post(
            "/api/process",
            {
                "image_id": self.demo_upload["image_id"],
                "preset": "color_illustration",
                "options": {"upscale": 1, "trim": True, "padding": 12},
            },
        ) as response:
            result = json.loads(response.read().decode("utf-8"))
        result_id = result["result_id"]
        width, height = result["width"], result["height"]
        annotations = [
            {
                "label": "Left & <button>",
                "tx": round(width * 0.7, 2),
                "ty": round(height * 0.6, 2),
                "bx": round(width * 0.2, 2),
                "by": round(height * 0.2, 2),
            },
            {
                "label": "Wheel",
                "tx": round(width * 0.4, 2),
                "ty": round(height * 0.25, 2),
                "bx": round(width * 0.65, 2),
                "by": round(height * 0.65, 2),
            },
        ]

        with self._post(
            "/api/export",
            {
                "result_id": result_id,
                "format": "png",
                "background": "transparent",
                "annotations": annotations,
                "font_size": 28,
            },
        ) as response:
            png = response.read()
            self.assertIn("image/png", response.headers.get("Content-Type", ""))
            disposition = response.headers.get("Content-Disposition", "")
            self.assertIn("attachment", disposition)
            self.assertIn("-annotated.png", disposition)
        with Image.open(io.BytesIO(png)) as image:
            self.assertEqual("RGBA", image.mode)
            self.assertEqual((width, height), image.size)
            self.assertIn(0, set(np.unique(np.asarray(image.getchannel("A"))).tolist()))

        with self._post(
            "/api/export",
            {
                "result_id": result_id,
                "format": "svg",
                "background": "white",
                "annotations": annotations,
                "font_size": 28,
            },
        ) as response:
            svg = response.read().decode("utf-8")
            self.assertIn("image/svg+xml", response.headers.get("Content-Type", ""))
            self.assertIn("-annotated.svg", response.headers.get("Content-Disposition", ""))
        self.assertIn("&lt;button&gt;", svg)
        root = ET.fromstring(svg)
        labels = [
            node.text
            for node in root.iter()
            if node.tag.endswith("text") and node.attrib.get("fill") == "#000000"
        ]
        self.assertEqual(["Left & <button>", "Wheel"], labels)
        self.assertTrue(any(node.tag.endswith("path") for node in root.iter()))

        with self._post(
            "/api/export",
            {
                "result_id": result_id,
                "format": "ico",
                "background": "transparent",
                "annotations": annotations,
                "font_size": 28,
            },
        ) as response:
            ico = response.read()
            self.assertIn("image/x-icon", response.headers.get("Content-Type", ""))
            self.assertIn("-annotated-icon.ico", response.headers.get("Content-Disposition", ""))
        with Image.open(io.BytesIO(ico)) as image:
            self.assertEqual("ICO", image.format)
            self.assertIn((256, 256), set(image.info.get("sizes", [])))

        with self._post(
            "/api/export",
            {
                "result_id": result_id,
                "format": "png",
                "background": "white",
                "annotations": [],
                "font_size": 28,
            },
        ) as response:
            plain_png = response.read()
            self.assertIn("-lineart.png", response.headers.get("Content-Disposition", ""))
        with Image.open(io.BytesIO(plain_png)) as image:
            self.assertEqual("L", image.mode)
            self.assertEqual((width, height), image.size)

    def test_annotation_export_validation(self) -> None:
        with self._post(
            "/api/process",
            {
                "image_id": self.demo_upload["image_id"],
                "preset": "color_illustration",
                "options": {"upscale": 1},
            },
        ) as response:
            result = json.loads(response.read().decode("utf-8"))
        result_id = result["result_id"]
        width, height = result["width"], result["height"]
        valid_annotation = {"label": "Left", "tx": 1, "ty": 1, "bx": 2, "by": 2}

        self.assert_api_error("POST", "/api/export", {}, 400, "missing_result")
        self.assert_api_error(
            "POST",
            "/api/export",
            {"result_id": "r_missing123456", "format": "png"},
            404,
            "result_not_found",
        )
        self.assert_api_error(
            "POST",
            "/api/export",
            {"result_id": result_id, "format": "jpg"},
            400,
            "invalid_format",
        )
        self.assert_api_error(
            "POST",
            "/api/export",
            {"result_id": result_id, "format": "png", "background": "green"},
            400,
            "invalid_background",
        )
        self.assert_api_error(
            "POST",
            "/api/export",
            {"result_id": result_id, "format": "png", "annotations": {"label": "x"}},
            400,
            "invalid_annotation",
        )
        self.assert_api_error(
            "POST",
            "/api/export",
            {
                "result_id": result_id,
                "format": "png",
                "annotations": [{**valid_annotation, "label": "   "}],
            },
            400,
            "invalid_annotation",
        )
        self.assert_api_error(
            "POST",
            "/api/export",
            {
                "result_id": result_id,
                "format": "png",
                "annotations": [{**valid_annotation, "tx": width + 1}],
            },
            400,
            "invalid_annotation",
        )
        self.assert_api_error(
            "POST",
            "/api/export",
            {
                "result_id": result_id,
                "format": "png",
                "annotations": [{**valid_annotation, "by": height + 1}],
            },
            400,
            "invalid_annotation",
        )
        self.assert_api_error(
            "POST",
            "/api/export",
            {
                "result_id": result_id,
                "format": "png",
                "annotations": [valid_annotation],
                "font_size": 5,
            },
            400,
            "invalid_annotation",
        )

    def test_upload_validation(self) -> None:
        self.assert_api_error("POST", "/api/upload", {"filename": "a.png", "data": ""}, 400, "invalid_upload")
        self.assert_api_error("POST", "/api/upload", {"filename": "a.png", "data": "not base64 !!!"}, 400, "invalid_upload")
        bad_image = base64.b64encode(b"not an image").decode("ascii")
        self.assert_api_error("POST", "/api/upload", {"filename": "a.png", "data": bad_image}, 400, "invalid_image")
        # Content-Type check
        request = urlrequest.Request(
            self.base_url + "/api/upload",
            data=b"{}",
            headers={"Content-Type": "text/plain", "Origin": self.base_url},
            method="POST",
        )
        with self.assertRaises(urlerror.HTTPError) as raised:
            urlrequest.urlopen(request, timeout=60)
        self.assertEqual(415, raised.exception.code)
        raised.exception.close()

    def test_process_validation(self) -> None:
        self.assert_api_error("POST", "/api/process", {"image_id": "i_missing123", "preset": "color_illustration"}, 404, "image_not_found")
        self.assert_api_error("POST", "/api/process", {"image_id": self.demo_upload["image_id"], "preset": "unknown"}, 400, "invalid_preset")
        self.assert_api_error(
            "POST",
            "/api/process",
            {"image_id": self.demo_upload["image_id"], "preset": "color_illustration", "options": {"padding": 9999}},
            400,
            "invalid_option",
        )
        self.assert_api_error("POST", "/api/process", {"image_id": self.demo_upload["image_id"], "preset": "color_illustration", "options": {"method": "skeleton"}}, 400, "invalid_option")

    def test_wrong_origin_and_host_are_rejected(self) -> None:
        self.assert_api_error(
            "POST", "/api/upload", {"filename": "a.png", "data": "x"}, 403, "forbidden_origin",
            headers={"Origin": "https://evil.example"},
        )
        connection = http.client.HTTPConnection("127.0.0.1", self.web.server_port, timeout=30)
        try:
            connection.putrequest("GET", "/api/config", skip_host=True)
            connection.putheader("Host", "evil.example")
            connection.endheaders()
            response = connection.getresponse()
            body = response.read().decode("utf-8")
            self.assertEqual(403, response.status)
            self.assertIn("不允许的请求来源", body)
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
