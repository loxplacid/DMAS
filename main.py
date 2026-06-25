import customtkinter as ctk
from ui.sidebar import Sidebar
from ui.view_manager import ViewManager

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

        # Initialize sidebar and view manager
        self.sidebar = Sidebar(self, on_nav=self.show_frame)
        self.sidebar.pack(side="left", fill="y")

        self.view_manager = ViewManager(self.container)

    def show_frame(self, frame_class):
        # Destroy any existing frame in the container
        for widget in self.container.winfo_children():
            widget.destroy()

        # Create and pack the new frame
        frame = frame_class(self.container)
        frame.pack(side="top", fill="both", expand=True)
        self.frames[frame_class.__name__] = frame

if __name__ == '__main__':
    app = App()
    app.mainloop()
