"""Desktop checks for the real library card selection and launch wiring."""
import os
import unittest
from unittest.mock import patch

from emulator_frontend.app import App


@unittest.skipUnless(os.environ.get('DISPLAY'), 'Requires a graphical desktop')
class LibraryUITests(unittest.TestCase):
    def test_cards_use_real_selection_and_launch_action(self):
        config = {'games': [{'name': 'Example', 'system': 'Nintendo DS', 'path': '/tmp/example.nds'},
                            {'name': 'Other', 'system': 'Wii', 'path': '/tmp/other.rvz'}],
                  'folders': [], 'commands': {}, 'control_commands': {}, 'core_profiles': {},
                  'active_cores': {}, 'performance': {}, 'input_bindings': {}}
        with patch('emulator_frontend.app.load_config', return_value=config), \
             patch.object(App, 'launch') as launch:
            app = App()
            try:
                app.withdraw()
                app.update()
                self.assertEqual(list(app.cards), [0, 1])
                app.cards[0].click()
                self.assertEqual(app.selected(), 0)
                app.toggle_library_view()
                self.assertEqual(app.selected(), 0)
                app.toggle_library_view()
                app.cards[1].open_game()
                self.assertEqual(app.selected(), 1)
                launch.assert_called_once()
                app.search.set('example')
                app.update()
                self.assertEqual(list(app.cards), [0])
            finally:
                app.destroy()
