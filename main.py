import customtkinter as ctk

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Central Frame Switching")
        self.geometry("400x300")

        # Create a frame to hold all other frames
        self.container = ctk.CTkFrame(self)
        self.container.pack(side="top", fill="both", expand=True)

        # Dictionary to hold all the frames
        self.frames = {}

        # Function to switch frames
        def show_frame(frame_class):
            frame_name = frame_class.__name__
            if frame_name not in self.frames:
                frame = frame_class(self.container, self)
                frame.grid(row=0, column=0, sticky="nsew")
                self.frames[frame_name] = frame
            self.frames[frame_name].tkraise()

        # Example frames
        class HomeFrame(ctk.CTkFrame):
            def __init__(self, parent, controller):
                super().__init__(parent)
                ctk.CTkLabel(self, text="Home").pack(pady=20)

        class SettingsFrame(ctk.CTkFrame):
            def __init__(self, parent, controller):
                super().__init__(parent)
                ctk.CTkLabel(self, text="Settings").pack(pady=20)

        # Create buttons to switch frames
        self.button_home = ctk.CTkButton(self, text="Home", command=lambda: show_frame(HomeFrame))
        self.button_home.pack(side="left", padx=10)
        self.button_settings = ctk.CTkButton(self, text="Settings", command=lambda: show_frame(SettingsFrame))
        self.button_settings.pack(side="right", padx=10)

if __name__ == "__main__":
    app = App()
    app.mainloop()