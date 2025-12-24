"""Error handling utilities for the GUI"""
import traceback
from functools import wraps
from PyQt6.QtWidgets import QMessageBox


def safe_slot(func):
    """Decorator to safely handle exceptions in Qt slots"""
    @wraps(func)
    def wrapper(self, *args, **kwargs):
        try:
            return func(self, *args, **kwargs)
        except Exception as e:
            error_msg = f"Error in {func.__name__}: {str(e)}\n\n{traceback.format_exc()}"
            print(error_msg)
            try:
                QMessageBox.critical(
                    self if hasattr(self, 'window') else None,
                    "Error",
                    f"An error occurred: {str(e)}"
                )
            except:
                pass
    return wrapper
