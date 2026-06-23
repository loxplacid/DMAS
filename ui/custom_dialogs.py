import customtkinter as ctk
import tkinter as tk

class CustomDialog(ctk.CTkToplevel):
    """A base class for custom dialogs."""
    def __init__(self, parent, title, text):
        super().__init__(parent)
        self.title(title)
        self.lift()
        self.attributes("-topmost", True)
        self.protocol("WM_DELETE_WINDOW", self._on_closing)
        self.resizable(False, False)
        self.grab_set()

        self._text = text
        self._user_input = None

    def _create_widgets(self):
        """This method is now called directly in the subclass __init__ after super().__init__()"""

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._label = ctk.CTkLabel(self,
                                   width=300,
                                   wraplength=300,
                                   fg_color="transparent",
                                   text=self._text,
                                   font=ctk.CTkFont(size=14))
        self._label.pack(padx=20, pady=20, expand=True, fill="both")

        # Center the window on the screen
        self.update_idletasks()
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        self.geometry(f"+{x}+{y}")

    def _on_closing(self):
        self.grab_release()
        self.destroy()

    def get_input(self):
        self.master.wait_window(self)
        return self._user_input

class CustomMessagebox(CustomDialog):
    """A modern messagebox with OK and Cancel options."""
    def __init__(self, parent, title, text, msg_type="info"):
        super().__init__(parent, title, text)
        self._create_widgets()  # Create the widgets from the base class immediately
        self.geometry("350x150")

        if msg_type == "info":
            icon = "ℹ️"
        elif msg_type == "error":
            icon = "❌"
        elif msg_type == "warning":
            icon = "⚠️"
        else:
            icon = ""

        self._label.configure(text=f"{icon} {text}")

        button_frame = ctk.CTkFrame(self, fg_color="transparent")
        button_frame.pack(pady=(0, 20))

        if msg_type in ["info", "error"]:
            ok_button = ctk.CTkButton(button_frame, text="OK", command=self._ok_event, width=100)
            ok_button.pack(padx=10, pady=10)
        elif msg_type == "yesno":
            yes_button = ctk.CTkButton(button_frame, text="Yes", command=self._yes_event, width=100)
            yes_button.pack(side="left", padx=10, pady=10)
            no_button = ctk.CTkButton(button_frame, text="No", command=self._no_event, width=100)
            no_button.pack(side="left", padx=10, pady=10)

    def _ok_event(self):
        self._user_input = True
        self.grab_release()
        self.destroy()

    def _yes_event(self):
        self._user_input = True
        self.grab_release()
        self.destroy()

    def _no_event(self):
        self._user_input = False
        self.grab_release()
        self.destroy()

def showinfo(title, message):
    msg_box = CustomMessagebox(None, title, message, "info")
    msg_box.get_input()

def showerror(title, message):
    msg_box = CustomMessagebox(None, title, message, "error")
    msg_box.get_input()

def askyesno(title, message):
    msg_box = CustomMessagebox(None, title, message, "yesno")
    return msg_box.get_input()

class CustomInputDialog(CustomDialog):
    """A modern input dialog."""
    def __init__(self, parent, title, text, initial_value=""):
        super().__init__(parent, title, text)
        self._create_widgets()  # Create the widgets from the base class immediately
        self.geometry("400x200")

        self._entry = ctk.CTkEntry(self, width=300)
        self._entry.pack(padx=20, pady=5)
        if initial_value:
            self._entry.insert(0, initial_value)

        button_frame = ctk.CTkFrame(self, fg_color="transparent")
        button_frame.pack(pady=20)

        ok_button = ctk.CTkButton(button_frame, text="OK", command=self._ok_event, width=100)
        ok_button.pack(side="left", padx=10)
        cancel_button = ctk.CTkButton(button_frame, text="Cancel", command=self._cancel_event, width=100)
        cancel_button.pack(side="left", padx=10)

    def _ok_event(self):
        self._user_input = self._entry.get()
        self.grab_release()
        self.destroy()

    def _cancel_event(self):
        self._user_input = None
        self.grab_release()
        self.destroy()
