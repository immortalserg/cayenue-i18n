# Cayenue i18n

Community localization for [Cayenue](https://github.com/sr99622/libonvif) 1.0.19 (ONVIF IP camera GUI).

Languages: Russian (ru), French (fr), German (de), Luxembourgish (lb); original English (en).

## Install (Linux)

Close Cayenue, then:

```bash
git clone https://github.com/immortalserg/cayenue-i18n.git
cd cayenue-i18n
python3 install.py ru   # Russian
python3 install.py fr   # French
python3 install.py de   # German
python3 install.py lb   # Luxembourgish
python3 restore.py      # English
```

Use `python3 install.py auto` to select the system language; `--path ~/programm/Cayenue` if auto-detection fails. Restart Cayenue after applying changes.

The installer backs up the original Python modules and only changes selected static labels. It does **not** modify ONVIF/RTSP settings, device credentials or recordings. Dynamic messages and state-related control labels may remain in English. Version 1.0.19 only. French, German and Luxembourgish translations require in-app and native-speaker review.

Independent community project; no upstream Cayenue source files are redistributed. Apache-2.0 license.

## Optional in-app language selector

Close Cayenue and run:

~~~bash
python3 install_gui.py --language en
~~~

Open Settings → Language, select a language and click Apply on exit. Close all Cayenue windows and restart. CLI commands remain available. Remove only the selector with python3 remove_gui.py. If migrating an unrecognized older Russian patch, restore its original files using its own restore.py first.
