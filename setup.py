from setuptools import setup

APP = ['mac_temp.py']
DATA_FILES = [
    'thermal_reader',
    ('assets', [
        'assets/snorunt.png',
        'assets/squirtle.png',
        'assets/charmander.png',
        'assets/magcargo.png',
    ]),
]
OPTIONS = {
    'argv_emulation': False,
    'plist': {
        'CFBundleName': 'Temperatura Mac',
        'CFBundleDisplayName': 'Temperatura Mac',
        'CFBundleIdentifier': 'com.masaifood.mactemp',
        'CFBundleShortVersionString': '1.0.0',
        'NSHighResolutionCapable': True,
    },
}

setup(
    app=APP,
    data_files=DATA_FILES,
    options={'py2app': OPTIONS},
    setup_requires=['py2app'],
)
