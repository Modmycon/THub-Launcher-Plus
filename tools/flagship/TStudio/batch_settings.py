# -*- coding: utf-8 -*-
"""Remembers the batch page's parameters, separately for each game (added 2026-12-26, not part of THub).
Each game keeps its own file: <game folder>/.thub/profile/batch_settings.json. Without a game folder:
Core/batch_settings.json. A change is saved within a second; opening another game loads that game's values."""
import json, os
from PyQt6.QtCore import QObject, QTime, QTimer
from PyQt6.QtWidgets import QApplication
from tstudio_core import TStudioCore

CHECKS = ('chk_mask', 'chk_glossary', 'chk_pua', 'chk_cjk_filter', 'chk_eng_filter', 'chk_dedup', 'chk_engine_filter', 'chk_peak')
NUMBERS = ('spin_delay', 'spin_retry', 'spin_threads')
TIMES = ('time_peak_start', 'time_peak_end')
COMMON = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Core', 'batch_settings.json')


class BatchSettingsKeeper(QObject):
    def __init__(self, dock):
        super().__init__(dock)
        self.dock, self.path, self.csv, self.root = dock, None, None, None
        self.defaults = self.saved = self.read_page()
        self.timer = QTimer(self)
        self.timer.setInterval(500)
        self.timer.timeout.connect(self.check)
        self.timer.start()
        QApplication.instance().aboutToQuit.connect(self.save_changes)

    def game_file(self):
        """The settings file of the game now open: from the open CSV, else THub's current project."""
        csv_path = getattr(self.dock.parent_window, 'csv_path', None)
        if csv_path != self.csv:
            self.csv, self.root = csv_path, None
            folder = os.path.dirname(os.path.abspath(csv_path)) if csv_path else ''
            while folder and folder != os.path.dirname(folder):
                if os.path.isdir(os.path.join(folder, '.thub')) or os.path.isfile(os.path.join(folder, 'thub_project.json')):
                    self.root = folder
                    break
                folder = os.path.dirname(folder)
        root = self.root or TStudioCore.get_project_path()
        return os.path.join(os.path.normpath(root), '.thub', 'profile', 'batch_settings.json') if root and os.path.isdir(root) else COMMON

    def read_page(self):
        d = self.dock
        v = {'batch_size': d.spin_batch_val.value(), 'over_100': d.chk_unlock_risk.isChecked(), 'token_burner': d.chk_token_burner.isChecked(),
             'peak_action': d.cbo_peak_action.currentIndex()}
        v.update({n: getattr(d, n).isChecked() for n in CHECKS})
        v.update({n: getattr(d, n).value() for n in NUMBERS})
        v.update({n: getattr(d, n).time().toString('HH:mm') for n in TIMES})
        return v

    def write_page(self, values):
        d, v = self.dock, dict(self.defaults)
        v.update({k: x for k, x in values.items() if k in v and type(x) is type(v[k])})     # skip unknown or damaged values
        d.chk_unlock_risk.blockSignals(True)            # the user already agreed once: no question again
        d.chk_unlock_risk.setChecked(v['over_100'])
        d.chk_unlock_risk.blockSignals(False)
        top = 500 if v['over_100'] else 100
        d.slider_batch.setRange(1, top)
        d.spin_batch_val.setRange(1, top)
        d.spin_batch_val.setValue(v['batch_size'])
        d.chk_token_burner.setChecked(v['token_burner'])     # before the threads: it changes them
        for n in CHECKS: getattr(d, n).setChecked(v[n])
        for n in NUMBERS: getattr(d, n).setValue(v[n])
        for n in TIMES:
            t = QTime.fromString(v[n], 'HH:mm')
            if t.isValid(): getattr(d, n).setTime(t)
        if 0 <= v['peak_action'] < d.cbo_peak_action.count(): d.cbo_peak_action.setCurrentIndex(v['peak_action'])

    def save_changes(self):
        try:
            now = self.read_page()
            if self.path is None or now == self.saved: return
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path + '.tmp', 'w', encoding='utf-8') as f: json.dump(now, f, ensure_ascii=False, indent=2)
            os.replace(self.path + '.tmp', self.path)
            self.saved = now
        except (OSError, RuntimeError) as e:            # disk trouble, or the page is already gone
            print(f'batch settings not saved: {e}')

    def check(self):
        if self.dock.is_running:                        # never change values under a running job
            self.save_changes()
            return
        path = self.game_file()
        if path != self.path:
            self.save_changes()                         # still the previous game's values
            values = {}
            try:
                with open(path, encoding='utf-8-sig') as f: values = json.load(f)
            except FileNotFoundError: pass
            except (OSError, ValueError) as e: print(f'batch settings not readable, using defaults: {e}')
            self.write_page(values if isinstance(values, dict) else {})
            self.path, self.saved = path, self.read_page()
            if values: self.dock.log(f'📌 โหลดพารามิเตอร์ที่บันทึกไว้ของเกมนี้แล้ว ({path})', '#a6e3a1')
        else:
            self.save_changes()
