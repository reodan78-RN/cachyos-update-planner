import re
from pathlib import Path

INSTALLER = Path(__file__).parent.parent / 'packaging' / 'install-desktop.sh'


def test_installer_isolates_python_dependencies_from_system():
    """Das venv nutzt --system-site-packages nur für gi/PySide6. Alle pip-Abhängigkeiten (NiceGUI, FastAPI,
    pydantic …) müssen im venv landen, sonst bricht ein Systemupdate mit nicht zusammenpassenden Paketen
    (z. B. python-pydantic 2.14.4 neben python-pydantic-core 2.50.2) den Start des Planers."""
    text = INSTALLER.read_text()
    assert '--system-site-packages' in text
    install = [line for line in text.splitlines() if re.search(r'pip"? install .*"\$SRC"', line)]
    assert install, 'pip-Installation des Planers nicht gefunden'
    assert all('--ignore-installed' in line for line in install)


def test_installer_self_test_imports_dependency_stack():
    """Der Selbsttest importiert den kompletten Web-Stack, damit eine kaputte Abhängigkeit sofort auffällt."""
    text = INSTALLER.read_text()
    selftest = next(line for line in text.splitlines() if 'import gi' in line)
    for module in ('webview', 'nicegui', 'httpx', 'pydantic'):
        assert module in selftest
