import importlib.util
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    'collect_licenses', PROJECT_ROOT / 'packaging' / 'collect-licenses.py'
)
collect_licenses = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(collect_licenses)


class LicenseCollectionTests(unittest.TestCase):
    def test_matches_package_library_directly_under_usr_lib(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            system_root = root / 'usr' / 'lib'
            bundle = root / 'bundle' / 'libBLT.2.5.so.8.6'
            source = system_root / bundle.name
            bundle.parent.mkdir(parents=True)
            source.parent.mkdir(parents=True)
            bundle.write_bytes(b'BLT exact bytes')
            source.write_bytes(b'BLT exact bytes')
            packages, missing = collect_licenses.package_owners(
                [bundle], f'tk8.6-blt2.5:amd64: {source}', roots=(system_root,)
            )
        self.assertEqual(packages, {'tk8.6-blt2.5'})
        self.assertEqual(missing, set())

    def test_matches_the_exact_bundled_library_and_ignores_other_app_copies(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            system_root = root / 'usr' / 'lib' / 'x86_64-linux-gnu'
            bundle_library = root / 'bundle' / 'libvulkan.so.1'
            direct_library = system_root / 'libvulkan.so.1'
            nested_library = system_root / 'alternate' / 'libvulkan.so.1'
            unrelated_library = root / 'usr' / 'lib' / 'unrelated-app' / 'libvulkan.so.1'
            for path in (bundle_library, direct_library, nested_library, unrelated_library):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'identical library bytes')

            query_output = '\n'.join((
                f'libvulkan1:amd64: {direct_library}',
                f'alternate-vulkan:amd64: {nested_library}',
                f'unrelated-app: {unrelated_library}',
                f'brave-browser: {root / "opt" / "brave" / "libvulkan.so.1"}',
            ))
            packages, missing = collect_licenses.package_owners(
                [bundle_library], query_output, roots=(system_root,)
            )

        self.assertEqual(packages, {'libvulkan1'})
        self.assertEqual(missing, set())

    def test_reports_a_library_when_no_package_file_matches_its_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            system_root = root / 'usr' / 'lib' / 'x86_64-linux-gnu'
            bundle_library = root / 'bundle' / 'libvulkan.so.1'
            source_library = system_root / 'libvulkan.so.1'
            bundle_library.parent.mkdir(parents=True)
            source_library.parent.mkdir(parents=True)
            bundle_library.write_bytes(b'patched bundle')
            source_library.write_bytes(b'original package')

            packages, missing = collect_licenses.package_owners(
                [bundle_library],
                f'libvulkan1:amd64: {source_library}',
                roots=(system_root,),
            )

        self.assertEqual(packages, set())
        self.assertEqual(missing, {'libvulkan.so.1'})
