import tkinter as tk


def click(event):
    global expression
    text = event.widget.cget("text")

    if text == "=":
        try:
            result = str(eval(expression))
            display_var.set(result)
            expression = result
        except Exception as e:
            display_var.set("Error")
            expression = ""
    elif text == "C":
        expression = ""
        display_var.set("")
    else:
        expression += str(text)
        display_var.set(expression)


root = tk.Tk()
root.title("CALCULATOR")
root.geometry("350x400")

expression = ""
display_var = tk.StringVar()


entry = tk.Entry(
    root,textvar= display_var, font="Arial 30 bold", bd=0,relief="flat",justify="right",fg="black",bg="white"
    )
entry.pack(fill="both", ipadx=0, pady=10, padx=10)

button_frame = tk.Frame(root, bg="white")
button_frame.pack()

buttons = [
    ["7", "8", "9", "/"],
    ["4", "5", "6", "*"],
    ["1", "2", "3", "-"],
    ["0", "C", "=", "+"],
]

for row in buttons:
    row_frame = tk.Frame(button_frame, bg="white")
    row_frame.pack(expand=True, fill="both")
    for b in row:

        if b in ["+", "-", "*", "/", "="]:
            fg_color = "orange"
        elif b == "C":
            fg_color = "red"
        else:
            fg_color = "white"

        btn = tk.Button(
            row_frame,text=b,font="Arial 18 bold",relief="flat", bd= .5,height=2, width=5, bg="black",
            fg=fg_color,activebackground="gray20", activeforeground=fg_color, highlightbackground="white"
        )
        btn.pack(side="left", expand=True, fill="both", padx=2, pady=2)
        btn.bind("<Button-1>", click)

root.mainloop()
