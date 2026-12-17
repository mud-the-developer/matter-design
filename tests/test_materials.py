import json
import math
import unittest

import numpy as np

from tools.render_materials import CAST_COLOR, MODES, ROOT, rgb, scene_light, surface, surface_layers


PRESETS = json.loads((ROOT / 'references' / 'presets.json').read_text(encoding='utf-8'))['modes']


def gray(field, shape):
    return np.broadcast_to(np.asarray(field, dtype=np.float32)[..., None], (*shape, 3)).copy()


class SurfaceTests(unittest.TestCase):
    def test_wide_and_tall_geometry_and_uncapped_radius(self):
        scene = gray(.48, (550, 550))
        p = PRESETS['silver']
        wide, tall = (41, 59, 466, 270), (59, 41, 270, 466)
        w = surface_layers(scene, wide, 'silver', p, illuminated_from=0)
        t = surface_layers(scene, tall, 'silver', p, illuminated_from=0)
        np.testing.assert_array_equal(w.mask, t.mask.T)
        np.testing.assert_array_equal(w.mask, surface_layers(
            scene, wide, 'silver', p, radius=270 * p['corner_radius'], illuminated_from=0).mask)
        # A 28 pt cap at two pixels per point rounds this corner less.
        limited = surface_layers(scene, wide, 'silver', p, radius=56, illuminated_from=0)
        self.assertLess(w.mask[16, 16], .1)
        self.assertGreater(limited.mask[16, 16], .6)
        self.assertTrue(np.any((w.mask > 0) & (w.mask < 1)))
        capsule = surface_layers(scene, wide, 'silver', p, radius=135, illuminated_from=0)
        self.assertEqual(capsule.mask[16, 16], 0)
        self.assertEqual(capsule.mask[0, 233], 1)
        straight = surface_layers(scene, wide, 'silver', p, radius=0, illuminated_from=0)
        self.assertEqual(straight.mask[0, 0], 1)
        with self.assertRaises(ValueError):
            surface_layers(scene, wide, 'silver', p, radius=135.25, illuminated_from=0)

    def test_warp_uses_short_side_when_rectangular_axes_are_exchanged(self):
        x = np.arange(320, dtype=np.float32)[None, :]
        scene = gray(.22 + .42 * np.exp(-((x - 59) / 9) ** 2), (240, 320))
        box = (49, 61, 222, 118)
        p = dict(PRESETS['liquid'], opacity=0, internal_shading=0, rim_luminance=0,
                 specular_intensity=0, microtexture_intensity=0)
        wide = surface_layers(scene, box, 'liquid', p, illuminated_from=0).body
        tall = surface_layers(scene.transpose(1, 0, 2), (61, 49, 118, 222),
                              'liquid', p, illuminated_from=90).body
        flat = surface_layers(scene, box, 'liquid', dict(p, refraction_strength=0), illuminated_from=0).body
        np.testing.assert_allclose(wide, tall.transpose(1, 0, 2), atol=.003, rtol=0)
        self.assertGreater(np.max(np.abs(wide[:, :24] - flat[:, :24])), .1)

    def test_separate_layers_reproduce_composite(self):
        x = np.linspace(-1, 1, 218, dtype=np.float32)[None, :]
        scene = gray(.47 + .35 * x, (165, 218))
        box = (49, 45, 119, 77)
        x, y, w, h = box
        for mode in MODES:
            with self.subTest(mode=mode):
                p = PRESETS[mode]
                layers = surface_layers(scene, box, mode, p, radius=32, illuminated_from=159)
                self.assertEqual(layers.body.shape, (h, w, 3))
                self.assertEqual(layers.mask.shape, (h, w))
                for layer in (layers.body, layers.mask, layers.shadow_alpha):
                    self.assertEqual(layer.dtype, np.float32)
                    self.assertGreaterEqual(layer.min(), 0)
                    self.assertLessEqual(layer.max(), 1)
                self.assertGreater(layers.shadow_alpha.max(), .01)
                sx, sy = layers.shadow_origin
                sh, sw = layers.shadow_alpha.shape
                expected = scene.copy()
                target = expected[sy:sy + sh, sx:sx + sw]
                alpha = layers.shadow_alpha[..., None]
                target[:] = target * (1 - alpha) + rgb(CAST_COLOR) * alpha
                target = expected[y:y + h, x:x + w]
                alpha = layers.mask[..., None]
                target[:] = target * (1 - alpha) + layers.body * alpha
                actual = surface(scene, box, mode, p, radius=32, illuminated_from=159)
                np.testing.assert_allclose(actual, expected, rtol=0, atol=1.2e-7)
                np.testing.assert_array_equal(actual[:sy], scene[:sy])
                np.testing.assert_array_equal(actual[:, :sx], scene[:, :sx])

    def test_peer_canvas_preserves_previous_pane_but_samples_clean_scene(self):
        scene = gray(.22, (152, 224))
        pristine = scene.copy()
        first = surface(scene, (9, 36, 99, 84), 'silver', PRESETS['silver'], illuminated_from=0)
        saved = first.copy()
        second = (78, 39, 105, 76)
        p = PRESETS['liquid']
        clean = surface(scene, second, 'liquid', p, illuminated_from=0)
        dirty = surface(first, second, 'liquid', p, illuminated_from=0)
        combined = surface(scene, second, 'liquid', p, illuminated_from=0, canvas=first)
        overlap = np.s_[55:91, 89:102]
        np.testing.assert_allclose(combined[overlap], clean[overlap], rtol=0, atol=1.2e-7)
        self.assertGreater(np.abs(combined[overlap] - dirty[overlap]).mean(), .1)
        np.testing.assert_array_equal(combined[:, :36], saved[:, :36])
        np.testing.assert_array_equal(first, saved)
        np.testing.assert_array_equal(scene, pristine)

    def test_scene_can_contradict_the_preset_at_different_brightness(self):
        x = np.linspace(-1, 1, 301, dtype=np.float32)[None, :]
        p = dict(PRESETS['liquid'], light_direction=180)
        for box, exposure in (((80, 85, 141, 72), 1), ((80, 85, 141, 72), .02),
                              ((80, 0, 141, 72), 1), ((0, 0, 301, 241), 1)):
            scene = gray(exposure * (.47 + .40 * x), (241, 301))
            body = surface_layers(scene, box, 'liquid', p).body
            from_right = surface_layers(scene, box, 'liquid', p, illuminated_from=0).body
            from_left = surface_layers(scene, box, 'liquid', p, illuminated_from=180).body
            np.testing.assert_allclose(body, from_right, rtol=0, atol=2e-6)
            self.assertGreater(np.max(np.abs(body - from_left)), .08)

    def test_scene_light_keeps_diagonal_angle_on_wide_tall_and_edge_boxes(self):
        x = np.arange(480, dtype=np.float32)[None, :] - 240
        y = np.arange(320, dtype=np.float32)[:, None] - 160
        p = dict(PRESETS['liquid'], light_direction=217)
        cases = (
            (45, (85, 110, 288, 72)),
            (45, (0, 110, 480, 72)),
            (45, (0, 110, 288, 72)),
            (128, (200, 0, 72, 240)),
        )
        for angle, box in cases:
            with self.subTest(angle=angle, box=box):
                rad = math.radians(angle)
                scene = gray(.5 + (x * math.cos(rad) + y * math.sin(rad)) / 800, (320, 480))
                inferred = surface_layers(scene, box, 'liquid', p).body
                expected = surface_layers(scene, box, 'liquid', p, illuminated_from=angle).body
                off_axis = surface_layers(scene, box, 'liquid', p, illuminated_from=angle - 30).body
                np.testing.assert_allclose(inferred, expected, rtol=0, atol=3e-6)
                self.assertGreater(np.max(np.abs(inferred - off_axis)), .02)
        # A one-pixel edge strip contracts rx to zero without failing or skewing y.
        vertical = gray(.5 + y / 600, (320, 480))
        np.testing.assert_allclose(scene_light(vertical, (0, 80, 1, 160), 217), (0.0, 1.0), rtol=0, atol=1e-6)

    def test_black_flat_symmetric_and_weak_light_fall_back(self):
        x = np.linspace(-1, 1, 301, dtype=np.float32)[None, :]
        p = dict(PRESETS['liquid'], light_direction=217)
        for box, field in (((80, 85, 141, 72), 0), ((80, 85, 141, 72), .42),
                           ((80, 85, 141, 72), .24 + .68 * x ** 2),
                           ((80, 85, 141, 72), .47 + .003 * x),
                           ((80, 0, 141, 72), .47 + .003 * x)):
            with self.subTest(box=box, maximum=np.max(field)):
                scene = gray(field, (241, 301))
                inferred = surface_layers(scene, box, 'liquid', p)
                fallback = surface_layers(scene, box, 'liquid', p, illuminated_from=217)
                np.testing.assert_array_equal(inferred.body, fallback.body)
                np.testing.assert_array_equal(inferred.shadow_alpha, fallback.shadow_alpha)

    def test_explicit_zero_overrides_scene_and_preset(self):
        x = np.linspace(-1, 1, 301, dtype=np.float32)[None, :]
        scene = gray(.47 - .40 * x, (241, 301))
        box = (80, 85, 141, 72)
        p = dict(PRESETS['liquid'], light_direction=90)
        explicit = surface_layers(scene, box, 'liquid', p, illuminated_from=0)
        expected = surface_layers(scene, box, 'liquid', p, illuminated_from=360)
        inferred = surface_layers(scene, box, 'liquid', p)
        fallback = surface_layers(scene, box, 'liquid', p, illuminated_from=90)
        np.testing.assert_allclose(explicit.body, expected.body, rtol=0, atol=2e-6)
        self.assertGreater(np.max(np.abs(explicit.body - inferred.body)), .08)
        self.assertGreater(np.max(np.abs(explicit.body - fallback.body)), .08)

    def test_large_edge_card_matches_the_same_card_in_extended_scene(self):
        x = np.arange(590, dtype=np.float32)[None, :]
        scene = gray(.28 + .53 * (.5 + .5 * np.sin(x / 38)), (190, 590))
        box = (127, 0, 331, 190)
        p = PRESETS['liquid']
        layers = surface_layers(scene, box, 'liquid', p, illuminated_from=38)
        self.assertEqual(layers.shadow_origin[1], 0)
        self.assertEqual(layers.shadow_alpha.shape[0], scene.shape[0])
        self.assertLess(layers.shadow_alpha[:, [0, -1]].max(), .5 / 255)
        clipped = surface(scene, box, 'liquid', p, illuminated_from=38)
        # The y-invariant scene is unchanged by edge replication. Moving its
        # top/bottom boundaries must not change the card or the surviving cast.
        expanded = np.pad(scene, ((72, 72), (0, 0), (0, 0)), mode='edge')
        moved = surface(expanded, (127, 72, 331, 190), 'liquid', p, illuminated_from=38)
        np.testing.assert_allclose(clipped, moved[72:-72], rtol=0, atol=3e-6)

    def test_cast_darkens_the_scene_outside_the_body_without_a_glow(self):
        scene = gray(.28, (133, 193))
        box = (49, 31, 89, 70)
        p = PRESETS['liquid']
        rendered = surface(scene, box, 'liquid', p, illuminated_from=180)
        self.assertLess(rendered[65, 142, 1], scene[65, 142, 1])
        self.assertTrue(np.all(rendered[:, 138:] <= scene[:, 138:]))


if __name__ == '__main__':
    unittest.main()
