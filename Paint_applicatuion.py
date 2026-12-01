import base64
import io
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox
from PIL import Image, ImageDraw

try:
    from PIL import ImageTk
    HAS_IMAGETK = True
except Exception:
    HAS_IMAGETK = False

NIGHT_BG = "#0B1026"
NIGHT_PANEL = "midnightblue"
NIGHT_BUTTON = "royalblue3"
NIGHT_HOVER = "cornflowerblue"
TEXT_COLOR = "lavender"
NIGHT_ACCENT = "gold"
FONT_MAIN = ("Arial", 11, "bold")

root = tk.Tk()
root.title("My Paint Application")
root.configure(bg=NIGHT_BG)

CANVAS_WIDTH = max(300, min(900, root.winfo_screenwidth() - 40))
CANVAS_HEIGHT = max(300, min(550, root.winfo_screenheight() // 3))

canvas_frame = tk.Frame(root, bg=NIGHT_BUTTON, padx=4, pady=4)
canvas_frame.pack(padx=20, pady=15)

canvas = tk.Canvas(canvas_frame, width=CANVAS_WIDTH, height=CANVAS_HEIGHT,
                   bg="white", cursor="cross", highlightthickness=0)
canvas.pack()

image = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), "white")
draw = ImageDraw.Draw(image)
canvas_image = None

current_color = "black"
brush_size = 5
tool = "brush"
start_x = start_y = None
last_x = last_y = None
preview_shape = None

SHAPE_TOOLS = ("line", "rectangle", "oval", "triangle")

fill_var = tk.BooleanVar(value=False)

undo_stack = []
MAX_UNDO = 30

QUICK_COLORS = ["black", "red", "blue",
                "forestgreen", "yellow", "darkmagenta"]


def make_photo(pil_image):
    if HAS_IMAGETK:
        try:
            return ImageTk.PhotoImage(pil_image)
        except Exception:
            pass
    buffer = io.BytesIO()
    pil_image.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return tk.PhotoImage(data=encoded)


def set_color(color):
    global current_color, tool
    current_color = color
    if tool == "eraser":
        tool = "brush"
    color_button.config(bg=current_color, activebackground=current_color)


def choose_color():
    try:
        selected = colorchooser.askcolor(title="Choose a color")
    except Exception:
        messagebox.showinfo(
            "Color Chooser",
            "The color chooser is not available on this device.\n"
            "Use the quick color buttons instead.")
        return
    if selected[1] is not None:
        set_color(selected[1])


def set_tool(selected_tool):
    global tool
    tool = selected_tool


def change_brush_size(value):
    global brush_size
    brush_size = int(float(value))


def save_undo_state():
    undo_stack.append(image.copy())
    if len(undo_stack) > MAX_UNDO:
        undo_stack.pop(0)


def undo():
    global image, draw, preview_shape
    if not undo_stack:
        messagebox.showinfo("Undo", "Nothing to undo.")
        return
    image = undo_stack.pop()
    draw = ImageDraw.Draw(image)
    preview_shape = None
    refresh_canvas()


def get_draw_color():
    return "white" if tool == "eraser" else current_color


def draw_dot(x, y):
    radius = brush_size / 2
    draw.ellipse((x - radius, y - radius, x + radius, y + radius),
                 fill=get_draw_color())


def start_drawing(event):
    global last_x, last_y, start_x, start_y
    save_undo_state()
    last_x, last_y = event.x, event.y
    start_x, start_y = event.x, event.y
    if tool in ("brush", "eraser"):
        radius = brush_size / 2
        canvas.create_oval(event.x - radius, event.y - radius,
                           event.x + radius, event.y + radius,
                           fill=get_draw_color(), outline=get_draw_color())
        draw_dot(event.x, event.y)


def draw_motion(event):
    global last_x, last_y
    color = get_draw_color()
    if tool in ("brush", "eraser"):
        canvas.create_line(last_x, last_y, event.x, event.y,
                           fill=color, width=brush_size,
                           capstyle=tk.ROUND, smooth=True)
        draw.line((last_x, last_y, event.x, event.y),
                  fill=color, width=brush_size)
        draw_dot(event.x, event.y)
        last_x, last_y = event.x, event.y
    else:
        preview_shape_drawing(event)


def get_shape_box(x, y):
    left, right = sorted((start_x, x))
    top, bottom = sorted((start_y, y))
    return left, top, right, bottom


def triangle_points(left, top, right, bottom):
    return [((left + right) / 2, top), (right, bottom), (left, bottom)]


def preview_shape_drawing(event):
    global preview_shape
    if preview_shape is not None:
        canvas.delete(preview_shape)
    fill_color = current_color if fill_var.get() else ""
    left, top, right, bottom = get_shape_box(event.x, event.y)
    if tool == "line":
        preview_shape = canvas.create_line(
            start_x, start_y, event.x, event.y,
            fill=current_color, width=brush_size)
    elif tool == "rectangle":
        preview_shape = canvas.create_rectangle(
            left, top, right, bottom,
            outline=current_color, fill=fill_color, width=brush_size)
    elif tool == "oval":
        preview_shape = canvas.create_oval(
            left, top, right, bottom,
            outline=current_color, fill=fill_color, width=brush_size)
    elif tool == "triangle":
        preview_shape = canvas.create_polygon(
            triangle_points(left, top, right, bottom),
            outline=current_color, fill=fill_color, width=brush_size)


def finish_drawing(event):
    global preview_shape
    if start_x is None:
        return
    fill_color = current_color if fill_var.get() else None
    left, top, right, bottom = get_shape_box(event.x, event.y)
    if tool == "line":
        draw.line((start_x, start_y, event.x, event.y),
                  fill=current_color, width=brush_size)
    elif tool == "rectangle":
        draw.rectangle((left, top, right, bottom), fill=fill_color,
                       outline=current_color, width=brush_size)
    elif tool == "oval":
        draw.ellipse((left, top, right, bottom), fill=fill_color,
                     outline=current_color, width=brush_size)
    elif tool == "triangle":
        points = triangle_points(left, top, right, bottom)
        if fill_color:
            draw.polygon(points, fill=fill_color)
        draw.line(points + [points[0]], fill=current_color,
                  width=brush_size, joint="curve")
    preview_shape = None
    refresh_canvas()


def refresh_canvas():
    global canvas_image
    canvas.delete("all")
    canvas_image = make_photo(image)
    canvas.create_image(0, 0, anchor="nw", image=canvas_image)


def clear_canvas():
    global image, draw, preview_shape
    answer = messagebox.askyesno(
        "Clear Canvas", "Are you sure you want to clear the canvas?")
    if not answer:
        return
    save_undo_state()
    image = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), "white")
    draw = ImageDraw.Draw(image)
    preview_shape = None
    refresh_canvas()


def open_image():
    global image, draw
    file_path = filedialog.askopenfilename(
        filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp")])
    if file_path:
        try:
            opened_image = Image.open(file_path).convert("RGB")
            opened_image = opened_image.resize((CANVAS_WIDTH, CANVAS_HEIGHT))
            save_undo_state()
            image = opened_image
            draw = ImageDraw.Draw(image)
            refresh_canvas()
        except Exception as error:
            messagebox.showerror("Error", f"Could not open image:\n{error}")


def save_image():
    file_path = filedialog.asksaveasfilename(
        defaultextension=".png",
        filetypes=[("PNG Image", "*.png"),
                   ("JPEG Image", "*.jpg"),
                   ("Bitmap Image", "*.bmp")])
    if file_path:
        try:
            image.save(file_path)
            messagebox.showinfo("Saved", "Your drawing has been saved!")
        except Exception as error:
            messagebox.showerror("Error", f"Could not save image:\n{error}")


def make_button(parent, text, command):
    return tk.Button(parent, text=text, command=command,
                     bg=NIGHT_BUTTON, fg=TEXT_COLOR,
                     activebackground=NIGHT_HOVER, activeforeground=TEXT_COLOR,
                     font=FONT_MAIN, relief="flat", padx=8, pady=8,
                     cursor="hand2")


toolbar = tk.Frame(root, bg=NIGHT_PANEL, padx=10, pady=8)
toolbar.pack(pady=5)

tool_row = tk.Frame(toolbar, bg=NIGHT_PANEL)
tool_row.pack(pady=3)
color_row = tk.Frame(toolbar, bg=NIGHT_PANEL)
color_row.pack(pady=3)
size_row = tk.Frame(toolbar, bg=NIGHT_PANEL)
size_row.pack(pady=3)
action_row = tk.Frame(toolbar, bg=NIGHT_PANEL)
action_row.pack(pady=3)

make_button(tool_row, "Brush",
            lambda: set_tool("brush")).pack(side="left", padx=3)
make_button(tool_row, "Eraser",
            lambda: set_tool("eraser")).pack(side="left", padx=3)
make_button(tool_row, "Line",
            lambda: set_tool("line")).pack(side="left", padx=3)
make_button(tool_row, "Rectangle",
            lambda: set_tool("rectangle")).pack(side="left", padx=3)
make_button(tool_row, "Oval",
            lambda: set_tool("oval")).pack(side="left", padx=3)
make_button(tool_row, "Triangle",
            lambda: set_tool("triangle")).pack(side="left", padx=3)

color_button = make_button(color_row, "Choose Color", choose_color)
color_button.pack(side="left", padx=(0, 10))

for quick_color in QUICK_COLORS:
    tk.Button(color_row, bg=quick_color, activebackground=quick_color,
              width=4, pady=8, relief="raised",
              highlightthickness=2, highlightbackground=TEXT_COLOR,
              command=lambda c=quick_color: set_color(c)
              ).pack(side="left", padx=3)

tk.Label(size_row, text="Brush Size:", bg=NIGHT_PANEL,
         fg=TEXT_COLOR, font=FONT_MAIN).pack(side="left", padx=(0, 5))

size_slider = tk.Scale(size_row, from_=1, to=100, orient="horizontal",
                       command=change_brush_size, length=250,
                       bg=NIGHT_PANEL, fg=TEXT_COLOR,
                       troughcolor=NIGHT_BUTTON, highlightthickness=0)
size_slider.set(5)
size_slider.pack(side="left", padx=3)

tk.Checkbutton(size_row, text="Fill shapes", variable=fill_var,
               bg=NIGHT_PANEL, fg=TEXT_COLOR, font=FONT_MAIN,
               activebackground=NIGHT_PANEL, activeforeground=TEXT_COLOR,
               selectcolor=NIGHT_ACCENT).pack(side="left", padx=(10, 0))

make_button(action_row, "Undo", undo).pack(side="left", padx=3)
make_button(action_row, "Clear", clear_canvas).pack(side="left", padx=3)
make_button(action_row, "Open", open_image).pack(side="left", padx=3)
make_button(action_row, "Save", save_image).pack(side="left", padx=3)

canvas.bind("<Button-1>", start_drawing)
canvas.bind("<B1-Motion>", draw_motion)
canvas.bind("<ButtonRelease-1>", finish_drawing)

root.mainloop()