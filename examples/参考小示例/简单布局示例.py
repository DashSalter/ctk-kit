import ctk_kit as kit

app = kit.HotApp(size=(1000, 800))

# 外层：上下
bor = kit.Frame(app)
bor.pack(fill='both', expand=True, padx=15, pady=15)
bor.grid_columnconfigure(0, weight=1) # 左右占满
bor.grid_rowconfigure(0, weight=8)   # top 占
bor.grid_rowconfigure(1, weight=2)   # bom 占

# 上面一行
top = kit.Frame(bor)
top.grid(row=0, column=0, sticky='nsew', pady=(0, 10))
top.grid_rowconfigure(0, weight=1)
top.grid_columnconfigure(0, weight=1)
top.grid_columnconfigure(1, weight=6)
top.grid_columnconfigure(2, weight=1)

c1 = kit.Card(top)
c1.grid(row=0, column=0, sticky='nsew', padx=(0, 10))
kit.SecondaryButton(c1, text='234').pack(pady=8)

c2 = kit.Card(top)
c2.grid(row=0, column=1, sticky='nsew', padx=(0, 10))
kit.SecondaryButton(c2, text='234').pack(pady=8)

c3 = kit.Card(top)
c3.grid(row=0, column=2, sticky='nsew')
kit.SecondaryButton(c3, text='234').pack(pady=8)

# 下面一块
bom = kit.Card(bor)
bom.grid(row=1, column=0, sticky='nsew')
kit.SecondaryButton(bom, text='234').pack(pady=8)

app.mainloop()
