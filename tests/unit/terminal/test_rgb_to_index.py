import pytest

from aideforge.terminal.rgb_to_index import (
    _XTERM_COLORS_LUV,
    _XTERM_COLORS_RGB,
    LuvColor,
    RgbColor,
    XyzColor,
    _generate_indices,
    _hex_to_rgb,
    _rgb_to_luv,
    _rgb_to_xyz,
    _xyz_to_luv,
    rgb_to_xterm_index,
    web_to_xterm_index,
)


class TestColorTypes:
    def test_rgb_color_creation(self):
        color = RgbColor(255, 128, 0)
        assert color.r == 255
        assert color.g == 128
        assert color.b == 0

    def test_xyz_color_creation(self):
        color = XyzColor(0.5, 0.3, 0.2)
        assert color.x == 0.5
        assert color.y == 0.3
        assert color.z == 0.2

    def test_luv_color_creation(self):
        color = LuvColor(50.0, 10.0, -5.0)
        assert color.L == 50.0
        assert color.u == 10.0
        assert color.v == -5.0


class TestHexToRgb:
    def test_standard_hex(self):
        rgb = _hex_to_rgb("#ff8000")
        assert rgb.r == 255
        assert rgb.g == 128
        assert rgb.b == 0

    def test_short_hex(self):
        rgb = _hex_to_rgb("#f80")
        assert rgb.r == 255
        assert rgb.g == 136  # 0x88
        assert rgb.b == 0

    def test_hex_without_hash(self):
        rgb = _hex_to_rgb("ff8000")
        assert rgb.r == 255
        assert rgb.g == 128
        assert rgb.b == 0

    def test_invalid_hex_length(self):
        with pytest.raises(ValueError, match="Hex color must be 6 characters"):
            _hex_to_rgb("#ff800")


class TestRgbToXyz:
    def test_black(self):
        rgb = RgbColor(0, 0, 0)
        xyz = _rgb_to_xyz(rgb)
        assert xyz.x == 0.0
        assert xyz.y == 0.0
        assert xyz.z == 0.0

    def test_white(self):
        rgb = RgbColor(255, 255, 255)
        xyz = _rgb_to_xyz(rgb)
        # D65 white point
        assert abs(xyz.x - 0.95047) < 0.01
        assert abs(xyz.y - 1.0) < 0.01
        assert abs(xyz.z - 1.08883) < 0.01

    def test_red(self):
        rgb = RgbColor(255, 0, 0)
        xyz = _rgb_to_xyz(rgb)
        assert xyz.x > 0.4
        assert xyz.y > 0.2
        assert xyz.z < 0.02

    def test_green(self):
        rgb = RgbColor(0, 255, 0)
        xyz = _rgb_to_xyz(rgb)
        assert xyz.x > 0.3
        assert xyz.y > 0.7
        assert xyz.z > 0.1

    def test_blue(self):
        rgb = RgbColor(0, 0, 255)
        xyz = _rgb_to_xyz(rgb)
        assert xyz.x > 0.1
        assert xyz.y > 0.07
        assert xyz.z > 0.9


class TestXyzToLuv:
    def test_black(self):
        xyz = XyzColor(0.0, 0.0, 0.0)
        luv = _xyz_to_luv(xyz)
        assert luv.L == 0.0
        assert luv.u == 0.0
        assert luv.v == 0.0

    def test_white(self):
        xyz = XyzColor(0.95047, 1.0, 1.08883)
        luv = _xyz_to_luv(xyz)
        assert abs(luv.L - 100.0) < 0.1
        assert abs(luv.u) < 0.1
        assert abs(luv.v) < 0.1

    def test_gray(self):
        xyz = XyzColor(0.2, 0.2, 0.2)
        luv = _xyz_to_luv(xyz)
        assert 0 < luv.L < 100


class TestRgbToLuv:
    def test_black(self):
        rgb = RgbColor(0, 0, 0)
        luv = _rgb_to_luv(rgb)
        assert luv.L == 0.0

    def test_white(self):
        rgb = RgbColor(255, 255, 255)
        luv = _rgb_to_luv(rgb)
        assert abs(luv.L - 100.0) < 0.1


class TestWebToXtermIndex:
    def test_black(self):
        idx = web_to_xterm_index("#000000")
        assert idx == 16

    def test_white(self):
        idx = web_to_xterm_index("#ffffff")
        assert idx == 231

    def test_red(self):
        idx = web_to_xterm_index("#ff0000")
        assert idx == 196

    def test_short_hex(self):
        idx = web_to_xterm_index("#f00")
        assert idx == 196

    def test_without_hash(self):
        idx = web_to_xterm_index("ff0000")
        assert idx == 196

    def test_invalid_hex(self):
        with pytest.raises(ValueError, match="Hex color must be 6 characters"):
            web_to_xterm_index("#ff00")


class TestRgbToXtermIndex:
    def test_black(self):
        idx = rgb_to_xterm_index((0, 0, 0))
        assert idx == 16

    def test_white(self):
        idx = rgb_to_xterm_index((255, 255, 255))
        assert idx == 231

    def test_red(self):
        idx = rgb_to_xterm_index((255, 0, 0))
        assert idx == 196

    def test_green(self):
        idx = rgb_to_xterm_index((0, 255, 0))
        assert idx == 46

    def test_blue(self):
        idx = rgb_to_xterm_index((0, 0, 255))
        assert idx == 21

    def test_gray(self):
        idx = rgb_to_xterm_index((128, 128, 128))
        assert idx == 244


class TestGenerateIndices:
    def test_count(self):
        colors = _generate_indices()
        # 16 system + 216 cube + 24 grayscale = 256
        assert len(colors) == 256

    def test_first_16_system_colors(self):
        colors = _generate_indices()
        # First 16 are system colors
        for i in range(16):
            assert isinstance(colors[i], RgbColor)

    def test_cube_colors(self):
        colors = _generate_indices()
        # Colors 16-231 are 6x6x6 cube = 216 colors
        for i in range(16, 232):
            assert isinstance(colors[i], RgbColor)

    def test_grayscale_ramp(self):
        colors = _generate_indices()
        # Colors 232-255 are grayscale
        for i in range(232, 256):
            assert isinstance(colors[i], RgbColor)
            c = colors[i]
            assert c.r == c.g == c.b


class TestXtermColorTables:
    def test_rgb_table_size(self):
        assert len(_XTERM_COLORS_RGB) == 256

    def test_luv_table_size(self):
        assert len(_XTERM_COLORS_LUV) == 256

    def test_luv_matches_rgb(self):
        for i, (rgb, luv) in enumerate(
            zip(_XTERM_COLORS_RGB, _XTERM_COLORS_LUV)
        ):
            computed = _rgb_to_luv(rgb)
            assert abs(computed.L - luv.L) < 0.01
            assert abs(computed.u - luv.u) < 0.01
            assert abs(computed.v - luv.v) < 0.01


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
