"""Palettes et feuille de style Qt (sombre par défaut, clair en option)."""
DARK = dict(bg="#070d24", bg2="#0f1b42", panel="rgba(255,255,255,0.055)", panel_hi="rgba(255,255,255,0.10)",
            border="rgba(255,255,255,0.12)", text="#e8eefc", muted="#9aa7c7", cyan="#38d6ff", violet="#966eff",
            ok="#35d08a", warn="#ffb454", err="#ff6b81", input="rgba(8,16,48,0.85)", formula="#e8eefc", dark=True)
LIGHT = dict(bg="#eef3fb", bg2="#dfe8f8", panel="rgba(255,255,255,0.85)", panel_hi="rgba(255,255,255,1)",
             border="rgba(20,40,100,0.18)", text="#13203f", muted="#5b6a8c", cyan="#0a8fd1", violet="#6a3de0",
             ok="#17915b", warn="#c77a00", err="#d6334d", input="rgba(255,255,255,0.95)", formula="#13203f", dark=False)


def palette(name):
    return DARK if name == "dark" else LIGHT


def qss(p) -> str:
    return f"""
* {{ font-family: 'Inter','Segoe UI',sans-serif; font-size: 14px; color: {p['text']}; }}
QToolTip {{ background:{p['bg2']}; color:{p['text']}; border:1px solid {p['border']}; padding:4px; }}
QFrame#card, QFrame#step {{ background:{p['panel']}; border:1px solid {p['border']}; border-radius:16px; }}
QFrame#sidebar {{ background:rgba(0,0,0,0.18); border-right:1px solid {p['border']}; }}
QWidget#titlebar {{ background:rgba(0,0,0,0.28); }}
QLabel#h1 {{ font-size:40px; font-weight:800; }}
QLabel#h2 {{ font-size:22px; font-weight:700; }}
QLabel#muted {{ color:{p['muted']}; }}
QLabel#brand {{ font-size:16px; font-weight:800; letter-spacing:2px; }}
QLabel#badge {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {p['cyan']},stop:1 {p['violet']}); color:white; border-radius:12px; font-weight:700; font-size:15px; }}
QLabel#pill_ok {{ background:rgba(53,208,138,0.18); color:{p['ok']}; border-radius:9px; padding:2px 10px; font-size:12px; }}
QLabel#pill_warn {{ background:rgba(255,180,84,0.18); color:{p['warn']}; border-radius:9px; padding:2px 10px; font-size:12px; }}
QLabel#rule {{ background:rgba(56,214,255,0.10); border-left:3px solid {p['cyan']}; padding:8px 10px; border-radius:6px; }}
QLabel#result {{ background:rgba(53,208,138,0.10); border-left:3px solid {p['ok']}; padding:8px 10px; border-radius:6px; }}
QLabel#error {{ background:rgba(255,107,129,0.14); border-left:3px solid {p['err']}; padding:8px 10px; border-radius:6px; color:{p['err']}; }}
QLineEdit, QPlainTextEdit, QComboBox, QDoubleSpinBox, QListWidget {{ background:{p['input']}; border:1px solid {p['border']}; border-radius:12px; padding:8px 12px; selection-background-color:{p['violet']}; }}
QLineEdit#bigInput {{ font-size:22px; padding:14px 18px; border:1.5px solid {p['cyan']}; border-radius:16px; }}
QLineEdit:focus, QPlainTextEdit:focus {{ border:1.5px solid {p['violet']}; }}
QPushButton {{ background:{p['panel_hi']}; border:1px solid {p['border']}; border-radius:12px; padding:9px 18px; font-weight:600; }}
QPushButton:hover {{ border:1px solid {p['cyan']}; }}
QPushButton#primary {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {p['cyan']},stop:1 {p['violet']}); color:white; border:none; font-size:16px; padding:12px 28px; }}
QPushButton#primary:hover {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {p['violet']},stop:1 {p['cyan']}); }}
QPushButton#nav {{ text-align:left; background:transparent; border:none; border-radius:12px; padding:11px 16px; font-weight:600; color:{p['muted']}; }}
QPushButton#nav:hover {{ background:{p['panel']}; color:{p['text']}; }}
QPushButton#nav:checked {{ background:rgba(56,214,255,0.14); color:{p['text']}; border-left:3px solid {p['cyan']}; border-radius:6px; }}
QPushButton#chip {{ border-radius:16px; padding:6px 14px; font-size:13px; }}
QPushButton#winbtn {{ background:transparent; border:none; border-radius:0; padding:0; font-size:15px; min-width:46px; min-height:34px; }}
QPushButton#winbtn:hover {{ background:{p['panel_hi']}; }}
QPushButton#closebtn {{ background:transparent; border:none; border-radius:0; padding:0; font-size:15px; min-width:46px; min-height:34px; }}
QPushButton#closebtn:hover {{ background:#e81123; color:white; }}
QToolButton#sechead {{ background:{p['panel']}; border:1px solid {p['border']}; border-radius:14px; padding:12px 16px; font-size:16px; font-weight:700; text-align:left; }}
QToolButton#sechead:hover {{ border:1px solid {p['cyan']}; }}
QScrollArea {{ border:none; background:transparent; }}
QScrollBar:vertical {{ background:transparent; width:12px; margin:2px; }}
QScrollBar::handle:vertical {{ background:{p['border']}; border-radius:5px; min-height:30px; }}
QScrollBar::handle:vertical:hover {{ background:{p['cyan']}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height:0; width:0; }}
QTableWidget {{ background:rgba(255,255,255,0.04); gridline-color:{p['text']}; border:1.5px solid {p['text']}; font-size:16px; }}
QCheckBox {{ spacing:8px; }}
QCheckBox::indicator {{ width:18px; height:18px; border-radius:5px; border:1px solid {p['border']}; background:{p['input']}; }}
QCheckBox::indicator:checked {{ background:{p['cyan']}; border:1px solid {p['cyan']}; }}
QListWidget::item {{ padding:10px; border-radius:8px; }}
QListWidget::item:selected {{ background:rgba(56,214,255,0.18); }}
"""
