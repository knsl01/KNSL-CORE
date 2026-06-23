"""Unit tests for scripts/make-icons.py — icon generation module."""

import os
import sys
import tempfile
from unittest.mock import patch

import numpy as np
import pytest
from PIL import Image

# Add project root so we can import the script as a module
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# We need to import functions from make-icons.py.  Since the filename has a
# hyphen we use importlib.
import importlib.util

_spec = importlib.util.spec_from_file_location(
    "make_icons",
    os.path.join(os.path.dirname(__file__), "..", "scripts", "make-icons.py"),
)
make_icons = importlib.util.module_from_spec(_spec)

# Patch the top-level code (save calls at module level) so importing doesn't
# actually write files or require the font to exist.
with patch("builtins.print"):
    with patch.object(make_icons, "__name__", "make_icons"):
        # We'll exec only the function definitions, not the module-level calls.
        # Parse the source and only exec class/function defs + assignments.
        import ast

        _source_path = os.path.join(
            os.path.dirname(__file__), "..", "scripts", "make-icons.py"
        )
        with open(_source_path) as _f:
            _source = _f.read()

        _tree = ast.parse(_source)
        # Keep imports, assignments, and function definitions; skip bare expressions
        _filtered = [
            node
            for node in _tree.body
            if isinstance(
                node,
                (ast.Import, ast.ImportFrom, ast.Assign, ast.FunctionDef, ast.Expr),
            )
            and not (
                isinstance(node, ast.Expr)
                and isinstance(node.value, ast.Call)
            )
        ]
        _module = ast.Module(body=_filtered, type_ignores=[])
        ast.fix_missing_locations(_module)
        _code = compile(_module, _source_path, "exec")
        exec(_code, make_icons.__dict__)


# ---------------------------------------------------------------------------
# Tests for lerp()
# ---------------------------------------------------------------------------


class TestLerp:
    """Tests for the linear interpolation function."""

    def test_lerp_at_zero(self):
        """When t=0, result should equal a."""
        a = np.array([0.0, 0.0, 0.0])
        b = np.array([255.0, 255.0, 255.0])
        t = np.array([0.0])
        result = make_icons.lerp(a, b, t)
        np.testing.assert_array_almost_equal(result, [[0.0, 0.0, 0.0]])

    def test_lerp_at_one(self):
        """When t=1, result should equal b."""
        a = np.array([0.0, 0.0, 0.0])
        b = np.array([255.0, 255.0, 255.0])
        t = np.array([1.0])
        result = make_icons.lerp(a, b, t)
        np.testing.assert_array_almost_equal(result, [[255.0, 255.0, 255.0]])

    def test_lerp_at_half(self):
        """When t=0.5, result should be midpoint."""
        a = np.array([0.0, 100.0, 200.0])
        b = np.array([100.0, 200.0, 0.0])
        t = np.array([0.5])
        result = make_icons.lerp(a, b, t)
        np.testing.assert_array_almost_equal(result, [[50.0, 150.0, 100.0]])

    def test_lerp_vectorized(self):
        """lerp should work with multiple t values (broadcast)."""
        a = np.array([0.0, 0.0, 0.0])
        b = np.array([100.0, 100.0, 100.0])
        t = np.array([0.0, 0.25, 0.5, 0.75, 1.0])
        result = make_icons.lerp(a, b, t)
        expected = np.array([
            [0.0, 0.0, 0.0],
            [25.0, 25.0, 25.0],
            [50.0, 50.0, 50.0],
            [75.0, 75.0, 75.0],
            [100.0, 100.0, 100.0],
        ])
        np.testing.assert_array_almost_equal(result, expected)

    def test_lerp_with_negative_values(self):
        """lerp should handle negative values correctly."""
        a = np.array([-100.0, -50.0, 0.0])
        b = np.array([100.0, 50.0, 200.0])
        t = np.array([0.5])
        result = make_icons.lerp(a, b, t)
        np.testing.assert_array_almost_equal(result, [[0.0, 0.0, 100.0]])

    def test_lerp_extrapolation(self):
        """lerp with t > 1 should extrapolate beyond b."""
        a = np.array([0.0, 0.0, 0.0])
        b = np.array([100.0, 100.0, 100.0])
        t = np.array([2.0])
        result = make_icons.lerp(a, b, t)
        np.testing.assert_array_almost_equal(result, [[200.0, 200.0, 200.0]])


# ---------------------------------------------------------------------------
# Tests for render()
# ---------------------------------------------------------------------------


class TestRender:
    """Tests for the icon rendering function."""

    @pytest.fixture
    def mock_font(self):
        """Patch ImageFont.truetype and text drawing to avoid requiring the real font."""
        with patch("PIL.ImageFont.truetype") as mock_truetype, \
             patch("PIL.ImageDraw.ImageDraw.text") as mock_text, \
             patch("PIL.ImageDraw.ImageDraw.textlength", return_value=20.0):
            from PIL import ImageFont

            mock_truetype.return_value = ImageFont.load_default()
            yield mock_truetype

    def test_render_returns_image(self, mock_font):
        """render() should return a PIL Image."""
        img = make_icons.render(32)
        assert isinstance(img, Image.Image)

    def test_render_correct_size_32(self, mock_font):
        """render(32) should produce a 32x32 image."""
        img = make_icons.render(32)
        assert img.size == (32, 32)

    def test_render_correct_size_64(self, mock_font):
        """render(64) should produce a 64x64 image."""
        img = make_icons.render(64)
        assert img.size == (64, 64)

    def test_render_correct_size_192(self, mock_font):
        """render(192) should produce a 192x192 image."""
        img = make_icons.render(192)
        assert img.size == (192, 192)

    def test_render_correct_size_512(self, mock_font):
        """render(512) should produce a 512x512 image."""
        img = make_icons.render(512)
        assert img.size == (512, 512)

    def test_render_rgba_mode(self, mock_font):
        """render() should produce an RGBA image."""
        img = make_icons.render(32)
        assert img.mode == "RGBA"

    def test_render_no_wordmark(self, mock_font):
        """render() with wordmark=False should still produce correct size."""
        img = make_icons.render(32, wordmark=False)
        assert img.size == (32, 32)
        assert img.mode == "RGBA"

    def test_render_maskable(self, mock_font):
        """render() with maskable=True should produce correct size."""
        img = make_icons.render(512, maskable=True)
        assert img.size == (512, 512)
        assert img.mode == "RGBA"

    def test_render_maskable_no_wordmark(self, mock_font):
        """render() with maskable=True, wordmark=False should work."""
        img = make_icons.render(64, wordmark=False, maskable=True)
        assert img.size == (64, 64)

    def test_render_has_obsidian_background(self, mock_font):
        """The background should be obsidian (#0a0a0a)."""
        img = make_icons.render(64, wordmark=False)
        pixels = np.array(img)
        # Corner pixel should be background color
        corner = pixels[0, 0]
        assert corner[0] == 10  # R
        assert corner[1] == 10  # G
        assert corner[2] == 10  # B
        assert corner[3] == 255  # A (fully opaque)

    def test_render_contains_sphere(self, mock_font):
        """The center region should contain the sphere (non-background pixels)."""
        img = make_icons.render(64, wordmark=False)
        pixels = np.array(img)
        center = pixels[32, 32]
        # Center should NOT be the background color (should be sphere)
        is_bg = (center[0] == 10 and center[1] == 10 and center[2] == 10)
        assert not is_bg, "Center pixel should be part of the sphere, not background"

    def test_render_sphere_has_gradient(self, mock_font):
        """The sphere should have varying pixel values (gradient)."""
        img = make_icons.render(64, wordmark=False)
        pixels = np.array(img)
        # Sample several points across the center row
        row = pixels[32, 20:44, :3]
        # The gradient means not all pixels should be the same
        unique_colors = len(set(map(tuple, row.tolist())))
        assert unique_colors > 1, "Sphere should have a gradient (multiple colors)"

    def test_render_different_sizes_differ(self, mock_font):
        """Different size renders should not be identical."""
        img_32 = make_icons.render(32, wordmark=False)
        img_64 = make_icons.render(64, wordmark=False)
        assert img_32.size != img_64.size

    def test_render_wordmark_vs_no_wordmark(self, mock_font):
        """With wordmark=True, render calls ImageFont.truetype (font is loaded)."""
        make_icons.render(64)
        # truetype should be called when wordmark=True (default)
        mock_font.assert_called()

    def test_render_maskable_vs_regular(self, mock_font):
        """Maskable and regular renders should differ (different scaling)."""
        img_regular = make_icons.render(512, wordmark=False)
        img_maskable = make_icons.render(512, wordmark=False, maskable=True)
        arr_regular = np.array(img_regular)
        arr_maskable = np.array(img_maskable)
        assert not np.array_equal(arr_regular, arr_maskable)

    def test_render_small_size(self, mock_font):
        """render() should handle very small sizes (16px)."""
        img = make_icons.render(16, wordmark=False)
        assert img.size == (16, 16)
        assert img.mode == "RGBA"


# ---------------------------------------------------------------------------
# Tests for save()
# ---------------------------------------------------------------------------


class TestSave:
    """Tests for the save() function."""

    def test_save_creates_file(self):
        """save() should create a PNG file."""
        img = Image.new("RGBA", (32, 32), (10, 10, 10, 255))
        with tempfile.TemporaryDirectory() as tmpdir:
            # Temporarily override OUT
            original_out = make_icons.OUT
            make_icons.OUT = tmpdir
            try:
                make_icons.save(img, "test-icon.png")
                assert os.path.exists(os.path.join(tmpdir, "test-icon.png"))
            finally:
                make_icons.OUT = original_out

    def test_save_file_is_valid_image(self):
        """Saved file should be openable as a valid image."""
        img = Image.new("RGBA", (64, 64), (255, 0, 0, 255))
        with tempfile.TemporaryDirectory() as tmpdir:
            original_out = make_icons.OUT
            make_icons.OUT = tmpdir
            try:
                make_icons.save(img, "valid.png")
                loaded = Image.open(os.path.join(tmpdir, "valid.png"))
                assert loaded.size == (64, 64)
            finally:
                make_icons.OUT = original_out

    def test_save_preserves_dimensions(self):
        """Saved image should preserve the original dimensions."""
        img = Image.new("RGBA", (192, 192), (0, 0, 255, 255))
        with tempfile.TemporaryDirectory() as tmpdir:
            original_out = make_icons.OUT
            make_icons.OUT = tmpdir
            try:
                make_icons.save(img, "dims.png")
                loaded = Image.open(os.path.join(tmpdir, "dims.png"))
                assert loaded.size == (192, 192)
            finally:
                make_icons.OUT = original_out

    def test_save_prints_info(self, capsys):
        """save() should print the filename and dimensions."""
        img = Image.new("RGBA", (32, 32), (10, 10, 10, 255))
        with tempfile.TemporaryDirectory() as tmpdir:
            original_out = make_icons.OUT
            make_icons.OUT = tmpdir
            try:
                make_icons.save(img, "info.png")
                captured = capsys.readouterr()
                assert "info.png" in captured.out
                assert "(32, 32)" in captured.out
            finally:
                make_icons.OUT = original_out


# ---------------------------------------------------------------------------
# Tests for constants and configuration
# ---------------------------------------------------------------------------


class TestConstants:
    """Tests for the brand color constants."""

    def test_bg_color(self):
        """Background should be obsidian (#0a0a0a)."""
        assert make_icons.BG == (10, 10, 10)

    def test_ring_color(self):
        """Ring should be titanium (#c9cbd1)."""
        assert make_icons.RING == (201, 203, 209)

    def test_word_color(self):
        """Wordmark should be (#d7d9de)."""
        assert make_icons.WORD == (215, 217, 222)

    def test_gradient_start(self):
        """Gradient start (G0) should be highlight (#f3f4f6)."""
        np.testing.assert_array_equal(make_icons.G0, [243, 244, 246])

    def test_gradient_mid(self):
        """Gradient mid (G55) should be (#85878d)."""
        np.testing.assert_array_equal(make_icons.G55, [133, 135, 141])

    def test_gradient_end(self):
        """Gradient end (G100) should be dark (#1c1d1f)."""
        np.testing.assert_array_equal(make_icons.G100, [28, 29, 31])

    def test_out_directory(self):
        """OUT should point to the repo root (parent of scripts/)."""
        expected = os.path.dirname(
            os.path.dirname(os.path.abspath(
                os.path.join(os.path.dirname(__file__), "..", "scripts", "make-icons.py")
            ))
        )
        assert make_icons.OUT == expected


# ---------------------------------------------------------------------------
# Integration-style tests
# ---------------------------------------------------------------------------


class TestIntegration:
    """Higher-level tests combining multiple functions."""

    @pytest.fixture
    def mock_font(self):
        with patch("PIL.ImageFont.truetype") as mock_truetype, \
             patch("PIL.ImageDraw.ImageDraw.text") as mock_text, \
             patch("PIL.ImageDraw.ImageDraw.textlength", return_value=20.0):
            from PIL import ImageFont

            mock_truetype.return_value = ImageFont.load_default()
            yield mock_truetype

    def test_full_pipeline_favicon(self, mock_font):
        """Full pipeline: render small icon and save as .ico."""
        img = make_icons.render(64, wordmark=False)
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "favicon.ico")
            img.save(path, sizes=[(16, 16), (32, 32), (48, 48)])
            assert os.path.exists(path)
            assert os.path.getsize(path) > 0

    def test_full_pipeline_pwa_icon(self, mock_font):
        """Full pipeline: render 512px icon with wordmark."""
        img = make_icons.render(512)
        assert img.size == (512, 512)
        with tempfile.TemporaryDirectory() as tmpdir:
            original_out = make_icons.OUT
            make_icons.OUT = tmpdir
            try:
                make_icons.save(img, "icon-512.png")
                saved = Image.open(os.path.join(tmpdir, "icon-512.png"))
                assert saved.size == (512, 512)
            finally:
                make_icons.OUT = original_out

    def test_full_pipeline_apple_touch(self, mock_font):
        """Full pipeline: render 180px Apple touch icon."""
        img = make_icons.render(180)
        assert img.size == (180, 180)

    def test_all_standard_sizes(self, mock_font):
        """All standard icon sizes should render without error."""
        sizes = [16, 32, 64, 180, 192, 512]
        for size in sizes:
            img = make_icons.render(size, wordmark=(size >= 64))
            assert img.size == (size, size), f"Failed for size {size}"
