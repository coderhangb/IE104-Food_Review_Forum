import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError("Chua co venv hoac chua cai cai thu vien lien quan") from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
