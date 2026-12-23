"""Entry point for AIRCTRL Pro — Touchless AI Control Suite."""

from src.app import AirCtrlApp


def main() -> None:
    """Launch the AIRCTRL Pro desktop dashboard."""
    app = AirCtrlApp()
    app.mainloop()


if __name__ == "__main__":
    main()
