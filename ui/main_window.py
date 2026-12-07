"""Tinker UI"""
import csv
from datetime import date
from decimal import Decimal, InvalidOperation
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from config import EXPORT_DIR, CURRENCY
from services.accounting_service import AccountingService, money
from services.reporting_service import ReportingService
from services.backup_service import create_backup, restore_backup

BG,NAVY,BLUE,GREEN="#f5f7fb","#16233d","#2563d9","#15803d"
def fmt(c): return f"{CURRENCY}{money(c):,.2f}"

class AccountingApp(tk.Tk):
 def __init__(self):
  super().__init__();self.title("Ledgerly — Local Accounting");self.geometry("1160x720");self.minsize(960,620);self.configure(bg=BG);self.svc=AccountingService();self.rep=ReportingService();self._style();self._header();self._menu();self.tabs=ttk.Notebook(self);self.tabs.pack(fill="both",expand=True,padx=20,pady=(0,18));self.pages={}
  for name,build in [("Home",self.home),("Balances",self.accounts),("Journal",self.journal),("Customers",self.docs("invoice")),("Suppliers",self.docs("bill")),("Reports",self.reports)]:
   p=ttk.Frame(self.tabs);self.tabs.add(p,text=name);self.pages[name]=p;build(p)
 def _style(self):
  s=ttk.Style(self);s.theme_use("clam");s.configure("TNotebook",background=BG,borderwidth=0);s.configure("TNotebook.Tab",font=("Arial",11,"bold"),padding=(17,10));s.configure("Treeview",font=("Arial",10),rowheight=28);s.configure("Treeview.Heading",font=("Arial",10,"bold"));s.configure("Primary.TButton",foreground="white",background=BLUE,font=("Arial",10,"bold"),padding=(12,8))
 def _header(self):
  f=tk.Frame(self,bg=NAVY,height=72);f.pack(fill="x");f.pack_propagate(False);tk.Label(f,text="Ledgerly",bg=NAVY,fg="white",font=("Arial",22,"bold")).pack(side="left",padx=24,pady=16);tk.Label(f,text="A simple place to track money coming in and going out",bg=NAVY,fg="#cbd8f5",font=("Arial",11)).pack(side="left");ttk.Button(f,text="＋ Add money event",style="Primary.TButton",command=self.open_journal).pack(side="right",padx=24,pady=15)
 def _menu(self):
  m=tk.Menu(self);f=tk.Menu(m,tearoff=0);f.add_command(label="Create backup now",command=self.backup);f.add_command(label="Restore backup…",command=self.restore);f.add_separator();f.add_command(label="Exit",command=self.destroy);m.add_cascade(label="File",menu=f);h=tk.Menu(m,tearoff=0);h.add_command(label="Getting started",command=lambda:messagebox.showinfo("Getting started","1. Add the person or business you are working with.\n2. Create an invoice when someone owes you, or a bill when you owe someone.\n3. Record payments on the matching tab.\n4. Use Reports to see totals.\n\nFor another kind of money event, open Journal. Pick a category for each row, add the amount on the left or right, and make the two totals match. You can change a row by selecting it and clicking Change row."));m.add_cascade(label="Help",menu=h);self.config(menu=m)
 def heading(self,p,title,help):tk.Label(p,text=title,bg=BG,fg=NAVY,font=("Arial",20,"bold")).pack(anchor="w",padx=12,pady=(14,2));tk.Label(p,text=help,bg=BG,fg="#596579",font=("Arial",10)).pack(anchor="w",padx=12,pady=(0,10))
 def tree(self,p,cols,widths):
  box=ttk.Frame(p);box.pack(fill="both",expand=True,padx=12,pady=(5,12));t=ttk.Treeview(box,columns=cols,show="headings",selectmode="browse")
  for c,w in zip(cols,widths):t.heading(c,text=c);t.column(c,width=w,anchor="w")
  y=ttk.Scrollbar(box,orient="vertical",command=t.yview);t.configure(yscrollcommand=y.set);t.pack(side="left",fill="both",expand=True);y.pack(side="right",fill="y");return t
 def home(self,p):
  self.heading(p,"Good to see you","See what came in, what went out, and what is available.");cards=tk.Frame(p,bg=BG);cards.pack(fill="x",padx=10);self.card={}
  for text,key,color in [("Earned","revenue_cents",GREEN),("Spent","expenses_cents","#bc3f3f"),("Profit","net_income_cents",BLUE),("Cash on hand","cash_cents",NAVY)]:
   c=tk.Frame(cards,bg="white",width=245,height=105,highlightbackground="#d9e1ed",highlightthickness=1);c.pack(side="left",expand=True,fill="x",padx=5);c.pack_propagate(False);tk.Label(c,text=text,bg="white",fg="#5a6576",font=("Arial",10,"bold")).pack(anchor="w",padx=16,pady=(15,3));v=tk.Label(c,bg="white",fg=color,font=("Arial",18,"bold"));v.pack(anchor="w",padx=16);self.card[key]=v
  q=tk.LabelFrame(p,text="  Quick actions  ",font=("Arial",11,"bold"),padx=12,pady=12);q.pack(fill="x",padx=16,pady=20)
  for text,cmd in [("Make an invoice",lambda:self.tabs.select(self.pages["Customers"])),("Add another money event",self.open_journal),("Pay a bill",lambda:self.tabs.select(self.pages["Suppliers"])),("See reports",lambda:self.tabs.select(self.pages["Reports"]))]:ttk.Button(q,text=text,command=cmd).pack(side="left",padx=6)
  tk.Label(p,text="Tip: Start by adding a customer or supplier, then make an invoice or bill. Use “Add money event” for other activity.",bg="#eef3fb",fg=NAVY,anchor="w",justify="left",padx=14,pady=10,font=("Arial",10)).pack(fill="x",padx=16,pady=(0,8));self.note=tk.Label(p,bg="#e8f0ff",fg=NAVY,anchor="w",justify="left",padx=14,pady=12,font=("Arial",10));self.note.pack(fill="x",padx=16);ttk.Button(p,text="Refresh totals",command=self.refresh_home).pack(anchor="e",padx=16,pady=12);self.refresh_home()
 def refresh_home(self):
  d=self.rep.dashboard()
  for k,v in self.card.items():v.config(text=fmt(d[k]))
  self.note.config(text=f"You have {d['outstanding_invoices']} unpaid customer invoice(s). Customers owe you {fmt(d['receivable_cents'])}; you owe suppliers {fmt(d['payable_cents'])}.")
 def accounts(self,p):
  self.heading(p,"Balances","Select a category, then choose what you want to do. Balance changes are saved in the Journal.")
  form=tk.LabelFrame(p,text="  Add a category  ",padx=10,pady=8);form.pack(fill="x",padx=12)
  self.av=[tk.StringVar(),tk.StringVar(),tk.StringVar(value="Money spent (Expense)")]
  labels=["Code (any unused number)","Name (what to call it)","Kind"]
  kinds={"Money or things owned (Asset)":"Asset","Money owed (Liability)":"Liability","Owner's share (Equity)":"Equity","Money earned (Revenue)":"Revenue","Money spent (Expense)":"Expense"}
  for i,(label,var) in enumerate(zip(labels,self.av)):
   ttk.Label(form,text=label).grid(row=0,column=i,sticky="w",padx=4)
   widget=ttk.Combobox(form,textvariable=var,values=list(kinds),state="readonly",width=24) if i==2 else ttk.Entry(form,textvariable=var,width=23)
   widget.grid(row=1,column=i,padx=4)
  ttk.Button(form,text="Add category",style="Primary.TButton",command=self.add_account).grid(row=1,column=3,padx=10)
  ttk.Label(p,text="Add money or take money out of a category, or enter the balance it should have. Each change asks which other category it came from or went to.",wraplength=900,justify="left").pack(anchor="w",padx=16,pady=(10,4))
  bar=ttk.Frame(p);bar.pack(fill="x",padx=12,pady=4)
  ttk.Button(bar,text="＋ Add money",command=lambda:self.change_balance('add')).pack(side="left",padx=(0,6))
  ttk.Button(bar,text="− Take money out",command=lambda:self.change_balance('remove')).pack(side="left",padx=6)
  ttk.Button(bar,text="Set a new balance",style="Primary.TButton",command=lambda:self.change_balance('set')).pack(side="left",padx=6)
  ttk.Button(bar,text="Reload list",command=self.fill_accounts).pack(side="right")
  self.at=self.tree(p,["Code","Name","Kind","Current balance","Status"],[110,260,220,180,100]);self.fill_accounts()
 def add_account(self):
  code,name,kind_label=[v.get().strip() for v in self.av]
  if not code or not name:return messagebox.showwarning("A couple details needed","Enter an unused code and a name, like 6100 and School supplies.")
  category={"Money or things owned (Asset)":"Asset","Money owed (Liability)":"Liability","Owner's share (Equity)":"Equity","Money earned (Revenue)":"Revenue","Money spent (Expense)":"Expense"}.get(kind_label)
  try:
   self.svc.add_account(code,name,category);self.fill_accounts()
   for i,v in enumerate(self.av):v.set("" if i<2 else "Money spent (Expense)")
   messagebox.showinfo("Category added",f"{name} is ready. Select it below to change its balance.")
  except Exception as e:messagebox.showerror("Could not add category",str(e))
 def fill_accounts(self):
  for x in self.at.get_children():self.at.delete(x)
  friendly={"Asset":"Money or things owned","Liability":"Money owed","Equity":"Owner's share","Revenue":"Money earned","Expense":"Money spent"}
  for a in self.svc.accounts():
   self.at.insert("","end",iid=str(a['id']),values=(a['code'],a['name'],friendly.get(a['category'],a['category']),fmt(a['balance_cents']),"Ready" if a['active'] else "Hidden"))
 def change_balance(self,action):
  selected=self.at.selection()
  if not selected:return messagebox.showinfo("Select a category","Click the category you want to change first.")
  account_id=int(selected[0])
  try:BalanceChangeWindow(self,account_id,action)
  except Exception as e:messagebox.showerror("Could not open balance change",str(e))
 def journal(self,p):
  self.heading(p,"Journal","Use this for a money event that is not an invoice, bill, or payment. Example: record a snack purchase by adding an expense category on one side and cash on the other.");bar=ttk.Frame(p);bar.pack(fill="x",padx=12);ttk.Button(bar,text="＋ Add money event",style="Primary.TButton",command=self.open_journal).pack(side="left");ttk.Button(bar,text="Fix selected event",command=self.adjust).pack(side="left",padx=8);ttk.Button(bar,text="Undo selected event",command=self.reverse).pack(side="left",padx=8);ttk.Button(bar,text="Reload list",command=self.fill_entries).pack(side="right");self.jt=self.tree(p,["ID","Date","Reference","What happened","Status","Left side","Right side"],[55,100,135,330,90,110,110]);self.fill_entries()
 def fill_entries(self):
  for x in self.jt.get_children():self.jt.delete(x)
  for e in self.svc.entries():self.jt.insert("","end",values=(e['id'],e['entry_date'],e['reference'],e['description'],e['status'].title(),fmt(e['debit_cents']),fmt(e['credit_cents'])))
 def open_journal(self):self.tabs.select(self.pages["Journal"]);JournalWindow(self)
 def adjust(self):
  selection=self.jt.selection()
  if not selection:return messagebox.showinfo("Choose an entry","Select the posted event you want to fix.")
  row=self.jt.item(selection[0])["values"]
  if row[4] != "Posted":return messagebox.showinfo("Entry cannot be adjusted","Only a posted event can be fixed. Select the latest corrected event if you need another fix.")
  try:
   JournalWindow(self, adjust_entry_id=int(row[0]))
  except Exception as e:messagebox.showerror("Could not open adjustment",str(e))
 def reverse(self):
  s=self.jt.selection()
  if not s:return messagebox.showinfo("Choose an event","Select the event you want to undo first.")
  row=self.jt.item(s[0])["values"]
  if messagebox.askyesno("Undo this event?",f"Ledgerly will add a canceling event for “{row[3]}”. The original stays in your history."):
   try:self.svc.reverse_entry(row[0]);self.fill_entries();self.refresh_home();messagebox.showinfo("Event undone","The original and canceling event are both kept in your history.")
   except Exception as e:messagebox.showerror("Could not reverse",str(e))
 def docs(self,typ):
  party="customer" if typ=="invoice" else "supplier";noun=typ
  def build(p):
   self.heading(p,f"{party.title()}s & {noun}s",f"Step 1: add a {party}. Step 2: create a {noun}. Step 3: record payments here.");box=tk.LabelFrame(p,text=f"  Create {noun}  ",padx=10,pady=8);box.pack(fill="x",padx=12);pv,av,dv,xv=[tk.StringVar() for _ in range(4)];dv.set(date.today().isoformat());combo=ttk.Combobox(box,textvariable=pv,state="readonly",width=25);labels=[(party.title(),combo),("Amount (₱)",ttk.Entry(box,textvariable=av,width=13)),("Due date (YYYY-MM-DD)",ttk.Entry(box,textvariable=dv,width=18)),("What is it for?",ttk.Entry(box,textvariable=xv,width=28))]
   for i,(lab,w) in enumerate(labels):ttk.Label(box,text=lab).grid(row=0,column=i,sticky="w",padx=4);w.grid(row=1,column=i,padx=4)
   t=self.tree(p,["Number",party.title(),"Issued","Due","Total","Paid","Still owing","Status"],[135,190,100,100,110,100,120,80])
   def refresh():
    combo["values"]=[f"{z['id']} — {z['name']}" for z in self.svc.parties(party)]
    for i in t.get_children():t.delete(i)
    for d in self.svc.documents(typ):t.insert("","end",iid=str(d['id']),values=(d['number'],d['party_name'],d['issue_date'],d['due_date'],fmt(d['total_cents']),fmt(d['paid_cents']),fmt(d['balance_cents']),d['status'].title()))
   def create():
    try:self.svc.create_document(typ,int(pv.get().split(" — ")[0]),date.today().isoformat(),dv.get(),av.get(),xv.get());av.set("");xv.set("");refresh();self.refresh_home();messagebox.showinfo(noun.title()+" created",f"Your {noun} was posted to the books.")
    except Exception as e:messagebox.showerror("Could not create "+noun,str(e))
   ttk.Button(box,text=f"＋ Add {party}",command=lambda:PartyWindow(self,party,refresh)).grid(row=1,column=4,padx=8);ttk.Button(box,text=f"Create {noun}",style="Primary.TButton",command=create).grid(row=1,column=5,padx=4);a=ttk.Frame(p);a.pack(fill="x",padx=12);ttk.Button(a,text="Add payment to selected row",command=lambda:PaymentWindow(self,int(t.selection()[0]),refresh) if t.selection() else messagebox.showinfo("Choose a row",f"Click the {noun} you want to pay first.")).pack(side="left");ttk.Button(a,text="Reload list",command=refresh).pack(side="right");refresh()
  return build
 def reports(self,p):
  self.heading(p,"Reports","Pick a report to see where the money went. Export saves the report as a CSV file.");bar=ttk.Frame(p);bar.pack(fill="x",padx=12);[ttk.Button(bar,text=n,command=f).pack(side="left",padx=(0,6)) for n,f in [("Balance check",self.show_tb),("Earned and spent",self.show_is),("Money snapshot",self.show_bs)]];ttk.Button(bar,text="Export displayed report",style="Primary.TButton",command=self.export).pack(side="right");self.rname=tk.StringVar(value="Choose a report above");tk.Label(p,textvariable=self.rname,bg=BG,fg="#596579",font=("Arial",10,"italic")).pack(anchor="w",padx=14,pady=8);self.rt=self.tree(p,["Line","Amount"],[480,190])
 def report(self,n,rows):
  self.rname.set(n)
  for x in self.rt.get_children():self.rt.delete(x)
  for r in rows:self.rt.insert("","end",values=r)
 def show_tb(self):self.report("Balance check",[(f"{r['code']}  {r['name']}",fmt(r['debit_cents'] or r['credit_cents'])) for r in self.rep.trial_balance()])
 def show_is(self):
  r=self.rep.income_statement();self.report("Earned and spent",[("Earned",fmt(r['revenue_cents'])),("Spent",fmt(r['expenses_cents'])),("Left over",fmt(r['net_income_cents']))])
 def show_bs(self):
  r=self.rep.balance_sheet();self.report("Money snapshot",[("Things you own",fmt(r['assets_cents'])),("Things you owe",fmt(r['liabilities_cents'])),("Your share",fmt(r['total_equity_cents']))])
 def export(self):
  if not self.rt.get_children():return messagebox.showinfo("Nothing to export","Choose a report first.")
  path=EXPORT_DIR/"report.csv"
  with open(path,"w",newline="",encoding="utf-8") as f:csv.writer(f).writerows([["Line","Amount"]]+[self.rt.item(i)["values"] for i in self.rt.get_children()])
  messagebox.showinfo("Report saved",f"Saved as\n{path}\n\nYou can open it in Excel, Numbers, or Google Sheets.")
 def backup(self):messagebox.showinfo("Backup created",f"A safe copy was saved here:\n{create_backup()}")
 def restore(self):
  p=filedialog.askopenfilename(initialdir="backups",filetypes=[("Ledgerly backup","*.db")])
  if p and messagebox.askyesno("Restore backup?","This replaces your current records. Restart Ledgerly afterwards."):
   try:restore_backup(p);messagebox.showinfo("Backup restored","Close and reopen Ledgerly now.")
   except Exception as e:messagebox.showerror("Restore failed",str(e))

class PartyWindow(tk.Toplevel):
 def __init__(self,app,kind,done):
  super().__init__(app);self.app=app;self.kind=kind;self.done=done;self.title("Add "+kind);self.resizable(False,False);self.grab_set();self.v=[tk.StringVar() for _ in range(4)];f=ttk.Frame(self,padding=22);f.pack();ttk.Label(f,text="Add a "+kind,font=("Arial",16,"bold")).grid(row=0,columnspan=2,sticky="w",pady=(0,8))
  for i,l in enumerate(["Name *","Email","Phone","Address"]):ttk.Label(f,text=l).grid(row=i+1,column=0,sticky="w",pady=5);ttk.Entry(f,textvariable=self.v[i],width=38).grid(row=i+1,column=1)
  ttk.Button(f,text="Save",style="Primary.TButton",command=self.save).grid(row=5,column=1,sticky="e",pady=12)
 def save(self):
  if not self.v[0].get().strip():return messagebox.showwarning("Name needed","Please enter a name.",parent=self)
  try:self.app.svc.create_party(self.kind,*[x.get().strip() for x in self.v]);self.done();self.destroy()
  except Exception as e:messagebox.showerror("Could not save",str(e),parent=self)

class PaymentWindow(tk.Toplevel):
 def __init__(self,app,doc,done):
  super().__init__(app);self.app=app;self.doc=doc;self.done=done;self.title("Record payment");self.resizable(False,False);self.grab_set();self.a=tk.StringVar();self.r=tk.StringVar();f=ttk.Frame(self,padding=22);f.pack();ttk.Label(f,text="Record payment",font=("Arial",16,"bold")).grid(row=0,columnspan=2,sticky="w",pady=(0,8));ttk.Label(f,text="Amount").grid(row=1,column=0,sticky="w",pady=5);ttk.Entry(f,textvariable=self.a,width=24).grid(row=1,column=1);ttk.Label(f,text="Reference (optional)").grid(row=2,column=0,sticky="w",pady=5);ttk.Entry(f,textvariable=self.r,width=24).grid(row=2,column=1);ttk.Button(f,text="Save payment",style="Primary.TButton",command=self.save).grid(row=3,column=1,sticky="e",pady=14)
 def save(self):
  try:self.app.svc.record_payment(self.doc,date.today().isoformat(),self.a.get(),self.r.get());self.done();self.app.refresh_home();self.destroy();messagebox.showinfo("Payment recorded","The payment was safely saved.")
  except Exception as e:messagebox.showerror("Could not save payment",str(e),parent=self)

class BalanceChangeWindow(tk.Toplevel):
 def __init__(self,app,account_id,action):
  super().__init__(app);self.app=app;self.account_id=account_id;self.action=action
  self.title({"add":"Add money","remove":"Take money out","set":"Set a new balance"}[action]);self.resizable(False,False);self.transient(app);self.grab_set()
  accounts=app.svc.accounts();self.account=next(a for a in accounts if a['id']==account_id)
  self.labels={a['code']:f"{a['name']} ({a['code']})" for a in accounts if a['active'] and a['id']!=account_id}
  self.by_label={label:code for code,label in self.labels.items()}
  preferred=next((label for code,label in self.labels.items() if code=='1000'),next(iter(self.labels.values()),''))
  self.amount=tk.StringVar();self.other=tk.StringVar(value=preferred);self.day=tk.StringVar(value=date.today().isoformat())
  self.reason=tk.StringVar(value={"add":"Add money","remove":"Money taken out","set":"Balance correction"}[action])
  box=ttk.Frame(self,padding=20);box.pack(fill="both",expand=True)
  friendly={"Asset":"owned money or things","Liability":"money owed","Equity":"owner's share","Revenue":"money earned","Expense":"money spent"}[self.account['category']]
  ttk.Label(box,text=self.title(),font=("Arial",16,"bold")).grid(row=0,column=0,columnspan=2,sticky="w")
  ttk.Label(box,text=f"Category: {self.account['name']}  •  Current balance: {fmt(self.account['balance_cents'])}\nThis category tracks {friendly}.",wraplength=440,justify="left").grid(row=1,column=0,columnspan=2,sticky="w",pady=(8,14))
  ttk.Label(box,text="Amount (₱)" if action!='set' else "New balance (₱)").grid(row=2,column=0,sticky="w",pady=4)
  ttk.Entry(box,textvariable=self.amount,width=24).grid(row=2,column=1,sticky="ew",pady=4)
  ttk.Label(box,text={"add":"Where did it come from?","remove":"Where did it go?","set":"Use other category for difference"}[action]).grid(row=3,column=0,sticky="w",pady=4)
  ttk.Combobox(box,textvariable=self.other,values=list(self.labels.values()),state="readonly",width=32).grid(row=3,column=1,sticky="ew",pady=4)
  ttk.Label(box,text="Date (YYYY-MM-DD)").grid(row=4,column=0,sticky="w",pady=4)
  ttk.Entry(box,textvariable=self.day,width=24).grid(row=4,column=1,sticky="ew",pady=4)
  ttk.Label(box,text="Why are you changing it?").grid(row=5,column=0,sticky="w",pady=4)
  ttk.Entry(box,textvariable=self.reason,width=34).grid(row=5,column=1,sticky="ew",pady=4)
  ttk.Label(box,text="This makes a journal record so the change can be checked later. It does not erase old activity.",wraplength=440,justify="left").grid(row=6,column=0,columnspan=2,sticky="w",pady=(10,4))
  actions=ttk.Frame(box);actions.grid(row=7,column=0,columnspan=2,sticky="e",pady=(10,0))
  ttk.Button(actions,text="Cancel",command=self.destroy).pack(side="right",padx=5)
  ttk.Button(actions,text="Save balance change",style="Primary.TButton",command=self.save).pack(side="right",padx=5)
 def save(self):
  try:
   other_label=self.other.get()
   if other_label not in self.by_label:raise ValueError("Pick another category for the other side of this change.")
   self.app.svc.change_account_balance(self.account_id,self.action,self.amount.get(),self.by_label[other_label],self.day.get(),self.reason.get())
   self.app.fill_accounts();self.app.fill_entries();self.app.refresh_home();self.destroy()
   messagebox.showinfo("Balance updated","The new balance is saved. You can see the change in Journal.")
  except Exception as e:
   msg=str(e)
   if msg.startswith("[<class 'decimal.InvalidOperation'>") or "InvalidOperation" in msg:msg="Enter a valid amount, like 25.00."
   messagebox.showerror("Could not save balance change",msg,parent=self)


class JournalWindow(tk.Toplevel):
 def __init__(self,app,adjust_entry_id=None):
  super().__init__(app)
  self.app=app;self.adjust_entry_id=adjust_entry_id;self.lines=[]
  self.title("Fix a money event" if adjust_entry_id else "Add a money event");self.geometry("800x610");self.minsize(760,570);self.grab_set()
  self.account_labels={a['code']:f"{a['code']} — {a['name']}" for a in app.svc.accounts() if a['active']}
  f=ttk.Frame(self,padding=16);f.pack(fill="x")
  ttk.Label(f,text="Fix a money event" if adjust_entry_id else "Add a money event",font=("Arial",16,"bold")).grid(row=0,columnspan=4,sticky="w")
  self.day=tk.StringVar(value=date.today().isoformat());self.desc=tk.StringVar()
  ttk.Label(f,text="Date (YYYY-MM-DD)").grid(row=1,column=0,sticky="w",pady=(12,0))
  ttk.Entry(f,textvariable=self.day,width=16).grid(row=2,column=0,sticky="w")
  ttk.Label(f,text="What happened? Add a short note.").grid(row=1,column=1,sticky="w",padx=10,pady=(12,0))
  ttk.Entry(f,textvariable=self.desc,width=58).grid(row=2,column=1,columnspan=3,padx=10,sticky="w")
  add=ttk.LabelFrame(self,text="Add a row",padding=10);add.pack(fill="x",padx=16,pady=(4,0))
  self.ac=tk.StringVar();self.side=tk.StringVar(value="Left side");self.amt=tk.StringVar()
  ttk.Label(add,text="Category").grid(row=0,column=0,sticky="w")
  ttk.Label(add,text="Side").grid(row=0,column=1,sticky="w",padx=(8,0))
  ttk.Label(add,text="Amount").grid(row=0,column=2,sticky="w",padx=(8,0))
  ttk.Combobox(add,textvariable=self.ac,values=list(self.account_labels.values()),state="readonly",width=34).grid(row=1,column=0)
  ttk.Combobox(add,textvariable=self.side,values=["Left side","Right side"],state="readonly",width=14).grid(row=1,column=1,padx=8)
  ttk.Entry(add,textvariable=self.amt,width=16).grid(row=1,column=2,padx=8)
  ttk.Button(add,text="Add row",command=self.add).grid(row=1,column=3,padx=4)
  tk.Label(self,text="Tip: Put each amount on one side only. The left and right totals must match before you can save.",bg=BG,fg="#596579",anchor="w",wraplength=740,justify="left").pack(fill="x",padx=18,pady=8)
  self.t=tk.Treeview(self,columns=("Category","Left side","Right side"),show="headings",height=10,selectmode="browse")
  for c,w in (("Category",380),("Left side",160),("Right side",160)):
   self.t.heading(c,text=c);self.t.column(c,width=w,anchor="w")
  self.t.pack(fill="both",expand=True,padx=16,pady=4);self.t.bind("<Double-1>",lambda event:self.edit_line())
  b=ttk.Frame(self);b.pack(fill="x",padx=16,pady=(6,16))
  self.total=tk.Label(b,text="Left side: ₱0.00     Right side: ₱0.00",fg=NAVY,font=("Arial",11,"bold"));self.total.pack(side="left")
  ttk.Button(b,text="Change row",command=self.edit_line).pack(side="right")
  ttk.Button(b,text="Remove row",command=self.remove).pack(side="right",padx=6)
  ttk.Button(b,text="Save correction" if adjust_entry_id else "Save money event",style="Primary.TButton",command=self.post).pack(side="right",padx=8)
  if adjust_entry_id:
   entry,self.lines=app.svc.entry_details(adjust_entry_id)
   self.day.set(entry["entry_date"]);self.desc.set(entry["description"]);self.draw()

 def add(self):
  try:
   amount=Decimal(self.amt.get().strip());code=self.ac.get().split(" — ")[0]
   if not code or amount<=0:raise ValueError
   self.lines.append({"account":code,"debit":str(amount) if self.side.get()=="Left side" else 0,
                      "credit":str(amount) if self.side.get()=="Right side" else 0})
   self.ac.set("");self.amt.set("");self.draw()
  except (InvalidOperation,ValueError,IndexError):
   messagebox.showwarning("Check this row","Choose a category and enter an amount greater than zero, like 12.50.",parent=self)

 def edit_line(self):
  selected=self.t.selection()
  if not selected:return messagebox.showinfo("Choose a row","Click a row first, then choose Change row.",parent=self)
  index=int(selected[0]);line=self.lines[index]
  win=tk.Toplevel(self);win.title("Change this row");win.resizable(False,False);win.transient(self);win.grab_set()
  category=tk.StringVar(value=self.account_labels.get(line['account'],line['account']))
  side=tk.StringVar(value="Left side" if line['debit'] else "Right side")
  from services.accounting_service import cents
  amount=tk.StringVar(value=f"{money(cents(line['debit']) or cents(line['credit'])):.2f}")
  box=ttk.Frame(win,padding=18);box.pack()
  ttk.Label(box,text="Category").grid(row=0,column=0,sticky="w")
  ttk.Combobox(box,textvariable=category,values=list(self.account_labels.values()),state="readonly",width=34).grid(row=1,column=0,pady=(2,10))
  ttk.Label(box,text="Side").grid(row=0,column=1,sticky="w",padx=8)
  ttk.Combobox(box,textvariable=side,values=["Left side","Right side"],state="readonly",width=14).grid(row=1,column=1,padx=8)
  ttk.Label(box,text="Amount").grid(row=0,column=2,sticky="w")
  ttk.Entry(box,textvariable=amount,width=14).grid(row=1,column=2)
  def save():
   try:
    value=Decimal(amount.get().strip());code=category.get().split(" — ")[0]
    if not code or value<=0:raise ValueError
    self.lines[index]={"account":code,"debit":str(value) if side.get()=="Left side" else 0,
                       "credit":str(value) if side.get()=="Right side" else 0}
    self.draw();self.t.selection_set(str(index));win.destroy()
   except (InvalidOperation,ValueError,IndexError):
    messagebox.showwarning("Check this row","Enter a valid amount greater than zero.",parent=win)
  ttk.Button(box,text="Save row",style="Primary.TButton",command=save).grid(row=2,column=2,sticky="e",pady=(12,0))

 def draw(self):
  from services.accounting_service import cents
  for item in self.t.get_children():self.t.delete(item)
  for i,line in enumerate(self.lines):
   self.t.insert("","end",iid=str(i),values=(self.account_labels.get(line['account'],line['account']),
       fmt(cents(line['debit'])) if cents(line['debit']) else "",
       fmt(cents(line['credit'])) if cents(line['credit']) else ""))
  left=sum(cents(x['debit']) for x in self.lines);right=sum(cents(x['credit']) for x in self.lines)
  self.total.config(text=f"Left side: {fmt(left)}     Right side: {fmt(right)}")

 def remove(self):
  selected=self.t.selection()
  if not selected:return messagebox.showinfo("Choose a row","Click the row you want to remove first.",parent=self)
  self.lines.pop(int(selected[0]));self.draw()

 def post(self):
  try:
   if self.adjust_entry_id:
    if not messagebox.askyesno("Save this correction?","The original stays in the journal. Ledgerly will add a canceling entry and your corrected entry.",parent=self):return
    self.app.svc.adjust_entry(self.adjust_entry_id,self.day.get(),self.desc.get(),self.lines)
    title="Correction saved";detail="The original is kept, and the corrected event now appears in the journal."
   else:
    self.app.svc.post_entry(self.day.get(),self.desc.get(),self.lines)
    title="Money event saved";detail="Your event was saved to the journal."
   self.app.fill_entries();self.app.refresh_home();self.destroy();messagebox.showinfo(title,detail)
  except Exception as e:
   explanation=str(e)
   if explanation=="Debits must equal credits.":explanation="The two totals do not match yet. Select a row and choose Change row, or add another row, until both totals are the same."
   elif explanation=="An entry needs at least two lines.":explanation="Add at least two rows so the event has both sides."
   elif explanation.startswith("Unknown account:"):explanation="That category is no longer available. Choose another category."
   elif explanation=="Each line needs exactly one debit or credit.":explanation="Each row needs an amount on one side only. Change the row and clear the other side."
   messagebox.showerror("Please check this money event",explanation,parent=self)
