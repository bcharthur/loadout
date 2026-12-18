"""Asset Studio smoke tests: create temporary fake ARC/IND; never modify a game install."""
from io import BytesIO
from pathlib import Path
import json
from http.server import ThreadingHTTPServer
import struct
import tempfile
import threading
import unittest
from urllib.request import urlopen

from PIL import Image

from studio.assets import (AssetLibrary, BETA_INDEX_SHA256, INDEX_MAGIC,
                           TEXTURE_ARC, MAP_ARC, parse_index, dds_info)
from asset_studio import make_handler


def make_index(archives):
    blob = bytearray(struct.pack('<QQI', INDEX_MAGIC, 0, len(archives)))
    for name, entries in archives.items():
        blob.extend(bytes(24) + name.encode().ljust(12, b'\0'))
        blob.extend(struct.pack('<III', 0, 0, len(entries)))
        for ident, offset, size in entries:
            blob.extend(struct.pack('<I', ident))
        for ident, offset, size in entries:
            blob.extend(struct.pack('<III', offset, size, 0))
    return bytes(blob)


def fake_data(folder):
    folder = Path(folder)
    image = Image.new('RGBA', (8, 8), (230, 120, 35, 255))
    out = BytesIO()
    image.save(out, format='DDS')
    dds = out.getvalue()
    image.close()
    assert dds.startswith(b'DDS ')
    data = b'\0' * 4 + dds
    (folder / TEXTURE_ARC).write_bytes(data)
    metadata = b'level_fissure_botwave_assault_leveldataset\0'
    (folder / MAP_ARC).write_bytes(b'\0' * 4 + metadata)
    (folder / 'index.ind').write_bytes(make_index({
        TEXTURE_ARC: [(0xABCD1234, 4, len(dds))],
        MAP_ARC: [(0x1234ABCD, 4, len(metadata))]
    }))
    return dds


class AssetStudioTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.data = Path(self.temp.name)
        self.dds = fake_data(self.data)
        self.assets = AssetLibrary(self.data, check_sha=False)

    def tearDown(self):
        self.temp.cleanup()

    def test_dds_header(self):
        self.assertEqual(dds_info(self.dds)[:2], (8, 8))
        self.assertIsNone(dds_info(b'PNG ' + self.dds[4:]))

    def test_catalogue_and_map_reference(self):
        self.assertEqual(len(self.assets.textures), 1)
        self.assertEqual(self.assets.textures[0].id, 'ABCD1234')
        self.assertIn('level_fissure_botwave_assault_leveldataset', self.assets.map_references)
        self.assertEqual(self.assets.list_textures('abcd')[0].id, 'ABCD1234')
        self.assertEqual(self.assets.list_textures(minimum=512), [])

    def test_thumbnails_and_full_png(self):
        data = self.assets.preview('ABCD1234')
        self.assertEqual(data[:8], b'\x89PNG\r\n\x1a\n')
        with Image.open(BytesIO(data)) as png:
            self.assertEqual(png.size, (8, 8))
        self.assertTrue(self.assets.preview('ABCD1234', full=True).startswith(b'\x89PNG'))
        with self.assertRaises(KeyError):
            self.assets.preview('../../private', full=True)

    def test_index_validation(self):
        blob = (self.data / 'index.ind').read_bytes()
        self.assertEqual(len(parse_index(blob, check_sha=False)[TEXTURE_ARC]), 1)
        with self.assertRaises(ValueError):
            parse_index(blob, check_sha=True)
        with self.assertRaises(ValueError):
            parse_index(blob[:70], check_sha=False)

    def test_http_server(self):
        server = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(self.assets))
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()
        try:
            base = f'http://127.0.0.1:{server.server_port}'
            with urlopen(base + '/api/status') as r:
                status = json.load(r)
            self.assertEqual(status['textures'], 1)
            with urlopen(base + '/api/textures?q=abcd') as r:
                tex = json.load(r)
            self.assertEqual(tex['items'][0]['id'], 'ABCD1234')
            with urlopen(base + '/api/texture/ABCD1234/thumb.png') as r:
                self.assertEqual(r.read(8), b'\x89PNG\r\n\x1a\n')
            with urlopen(base + '/arena') as r:
                self.assertIn(b'BOTWAVE LAB', r.read())
        finally:
            server.shutdown()
            server.server_close()
            t.join(timeout=3)

    def test_actual_uploaded_index_structure(self):
        # Optional: validates the user's actual INDEX without the large archives.
        original = Path('/mnt/data/index.ind')
        if not original.exists():
            self.skipTest('Original index only present in analysis environment')
        tables = parse_index(original.read_bytes())
        self.assertEqual(len(tables), 24)
        self.assertEqual(len(tables[TEXTURE_ARC]), 1575)


if __name__ == '__main__':
    unittest.main()

class ClientProbeTests(unittest.TestCase):
    def test_string_offsets_and_utf16(self):
        from client_probe import scan, pe_machine
        data = b'x' * 13 + b'ues.loadout.com' + b'ZZ' + 'botwave'.encode('utf-16le')
        self.assertEqual(scan(data)['ues.loadout.com'][0]['offset_hex'], '0xD')
        self.assertEqual(scan(data)['botwave'][0]['encoding'], 'utf-16le')
        self.assertEqual(pe_machine(b'NOT PE'), 'Non PE')
