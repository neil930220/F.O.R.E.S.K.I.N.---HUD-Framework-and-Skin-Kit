"""Inventory icon regressions. Run with python3 tools/item_icons/test_cartridge.py."""
import unittest
from unittest.mock import patch
import cartridge as art


def icon(name, edid=''):
    return art.calibre(dict(type='AMMO', name=name, edid=edid))


class IconTests(unittest.TestCase):
    def test_shared_names(self):
        for key, names in {
            '9x18': ['9x18mm Makarov', '9 × 18mm, FMJ'],
            '762x54r': ['7.62x54R', '7.62x54mm Rimmed', '7.62x54mmR'],
            '308': ['7.62x51mm', '.308 Winchester'],
            '300win': ['.300 WinMag', '.300 Win Mag'],
            '410ga': ['.410 Gauge', '.410 Bore, Pellet'],
            '65grendel': ['6.5mm Grendel', '6.5 Grendal'],
            '408chey': ['.408 CheyTac', '.408 Chey Tac (FMJ)'],
            '357': ['.357 Magnum'],
        }.items():
            for name in names:
                with self.subTest(name=name):
                    self.assertEqual(icon(name), (key, ''))

    def test_distinct_tiles(self):
        for left, right in [('9x18mm', '9x19mm'), ('.32 ACP', '.32 S&W'),
                            ('9x39mm SP-5', '9x39mm SP-6'), ('.410 Bore', '.410 Bore, Slug'),
                            ('.410 Bore, Slug', '.410 Bore, 000 Buckshot'),
                            ('.30-06, Incendiary', '.30-06, Explosive')]:
            with self.subTest(left=left, right=right):
                self.assertNotEqual(art.key(*icon(left)), art.key(*icon(right)))
        self.assertEqual(art.CAL['410ga']['kind'], 'shell')

    def test_editor_ids(self):
        for edid, expected in [('ZLAmmo762x39mmArmorPiercing', ('762x39', 'ap')),
                               ('ZLAmmo762x51mm', ('308', '')), ('Ammo50AEJHPPlus', ('50ae', 'hp')),
                               ('Ammo9x39AP', ('9x39', 'ap')), ('ZLAmmo410GaSlug', ('410ga', 'slug'))]:
            self.assertEqual(icon('Localized', edid), expected)

    def test_model_and_fallback(self):
        for name in ['2mmEC', '4.7mm Caseless', 'HN Needle', 'RPG', 'Rocket', 'Missile', '9x18mm Ammo Box [20]']:
            self.assertIsNone(icon(name))
        self.assertTrue(icon('8.2x36mm')[0].startswith('g_'))
        with patch.dict(art.USER['map'], {'zlammo9x18mm': ('none', '')}):
            self.assertIsNone(icon('9x18mm', 'ZLAmmo9x18mm'))

    def test_all_profiles(self):
        for key, _, fill, _, _, _, stems in art.MOD_ART:
            self.assertTrue(0 < fill <= 1)
            for stem in stems.split():
                with self.subTest(stem=stem):
                    self.assertEqual(icon('', 'Ammo' + stem)[0], key)
            shapes, _, _, sx, sy = art.measure(key, '')
            self.assertGreater(min(sx, sy), 0)
            self.assertTrue(all(s['icon_fill'] == fill for s in shapes))


if __name__ == '__main__':
    unittest.main()
