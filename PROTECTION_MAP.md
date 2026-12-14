# G6.6 — خريطة الحماية المحلية

الخريطة التفصيلية لكل ورقة في `reports/PROTECTION_MAP.json`، وتشمل عدد الخلايا المفتوحة والصفوف الموجودة المقفلة والخلايا المدمجة وقواعد التحقق والجداول. هذه القواعد نفسها في `clean` و`test`، مع اختلاف عدد الصفوف المشغولة. كل خلية صيغة مقفلة، وكل ورقة محمية وبنية المصنف مقفلة.

**قاعدة الإدخال:** يُفتح فقط العمود المسمى أدناه في صف فارغ بمفتاح A فارغ. يصبح السجل الذي كان موجودًا وقت إنشاء النسخة مقفلًا كاملًا، حتى لو كان مسودة. بعد إدخال مسودة جديدة، لا يتحول قفلها تلقائيًا عند الاعتماد؛ يجب أن يعيد المالك تجميد النسخة المعتمدة وإجراء الحماية مجددًا قبل نشرها. الخلايا المفتوحة في الصفوف الفارغة ليست تصريحًا بالموافقة أو الدفع.

| المصنف | الورقة | أعمدة المسودة المفتوحة في الصفوف الفارغة | المجال | بقية الخلايا |
|---|---|---|---|---|
| V8 | Settings | B11 (لغة العرض فقط) | 11 | الإعدادات والفترات المالية للمالك |
| V8 | Ingredients, Products, Recipes | A:I؛ A:D,G:H؛ A:C | 5:154؛ 5:154؛ 5:304 | صيغ المخزون والتكلفة مقفلة |
| V8 | Orders, SaleLines, PrepUsage | A:F؛ A:F,O؛ A:E,L | 5:404؛ 5:804؛ 5:1204 | الصيغ مقفلة |
| V8 | Suppliers, Bills, Receiving, SupplierReturns | A:D,H؛ A:D؛ A:F,K:L؛ A:F | 5:154؛ 5:304؛ 5:504؛ 5:304 | الاعتماد والاستلام النهائي مقفلان |
| V8 | Receipts, Payments | A:F,H:J؛ A:G,I:K | 5:704؛ 5:3604 | G في Receipts، H/L/M في Payments مقفلة؛ تأكيد المالك مستقل |
| V8 | Returns, Expenses, Attendance, Payroll | A:D,H؛ A:F؛ A:F,I:J؛ A:I | 5:254؛ 5:254؛ 5:704؛ 5:1204 | E في Returns، G في Expenses، L وJ:K/M:O في Payroll مقفلة |
| V8 | Adjustments, Reconcile, DailyClose | A:F,J؛ A:C,G:I؛ A | 5:304؛ 5:704؛ 5:369 | اعتماد الحركة، المطابقة والإغلاق مقيد |
| V8 | LotIssues, OpeningLots, FEFO_Review | A:E,G:H؛ A:F,L:M؛ A:B,H:I,L | 5:1204؛ 5:154؛ 5:1204 | J في LotIssues، G في OpeningLots، G في FEFO_Review مقفلة؛ أي خلية فيها صيغة تبقى مقفلة حتى لو ورد عمودها هنا |
| Payroll Master | Attendance, Adjustments | A:G,J؛ A:E,H | 5:6204؛ 5:3104 | H في Attendance وF في Adjustments للمراجعة المقيدة |
| Payroll Master | Payroll, PayrollPayments | A:D,V؛ A:G | 5:1204؛ 5:3604 | O:R في Payroll وH:J في PayrollPayments، وسائر الصيغ، مقفلة |
| Payroll Master | G5Leave, G5Advances, G5Recovery | A:D,G:H؛ A:E؛ A:F | 5:3104؛ 5:1204؛ 5:1204 | قرارات المراجعة/الاعتماد مقفلة |

**القراءة فقط أو إجراء المالك المقيّد:** V8: Accounts، Employees، Inventory، COA، Journal، TrialBalance، Dashboard، Monthly، Audit، ProductProfit، LotBalances، LotReconcile، Capacity، السجلات الفنية وCloseArchive وRecipeVersions. Payroll Master: START، Config، Employees، Controls، TestCases، DemoDashboard، G2Approvals، G2PaymentEvidence، G3Roles، G3Access، G6Close، G4Bridge، G7Payslip، G8Readiness، V31Sessions، V31Daily، V31Events، V31Control، ContractTerms، PeriodCoverage، G2Scenarios. جميع الأوراق غير المسماة في جدول المسودات مقفلة بالكامل.

**حد الحماية:** `sheetProtection` و`lockStructure` مفعّلان بلا كلمة مرور مضمنة. يمكن لصاحب الملف إزالة الحماية غير المحمية بسر؛ لا توجد مصادقة أو تشفير أو فصل هوية داخل XLSX. يختار المالك سرًا محليًا في Excel بعد قبول النسخة ولا يرسله إلى أي شخص أو إلى هذه الحزمة. فرض الأدوار ومنع استبدال نسخة معتمدة يتطلب صلاحيات ملفات OneDrive مستقلة واختبار حسابات حقيقية.
# G7 protection and permissions

لم يعدل G7 أي XLSX؛ خريطة G6.6 أدناه ما زالت الخريطة الفعلية. قورنت الأربع ملفات بالمصدر بايتا وفحصت أوراقها وصيغها. لا يفتح COA لحساب جديد تلقائيا ولا تفتح خلايا تأكيد التحصيل والاعتماد.

| العملية | دور واجهة POS المحلية | حد الحماية |
| --- | --- | --- |
| إعداد المالك والمستخدم والمنيو والوسائل والنسخة الخاصة | Owner | جلسة محلية؛ مالك الجهاز يستطيع الوصول إلى runtime |
| تسجيل الطلب والدفع | Cashier, Manager, Owner | SQLite ومعرفات؛ لا تقديم XLSX عبر HTTP |
| تحقق وصول المال | Manager, Accountant, Owner مختلف عن المسجل | لا API بنكي؛ يحتاج مطابقة مستقلة |
| مرتجع/إلغاء | Manager, Owner | طلب مراجعة دون حذف أو رد آلي |
| لقطة المراجعة | Manager, Accountant, Owner | لا تمنح صلاحيات Microsoft |
| حضور الموظف | Employee عبر PIN مستقل في TimeClock | localStorage/V4 ليس فصل هوية قويا |

اختبار صلاحيات Excel Online وحسابات Microsoft وتجميد الصفوف بعد الاعتماد مفتوح. التفاصيل القديمة أدناه لا تزال صحيحة.



## G8 local additions

The G8 POS adds one local `print_events` ledger table. Inserts are constrained to roles Cashier, Manager, or Owner; event types are `RECEIPT` or `KITCHEN`; outcomes are `REQUESTED` or operator-reported `FAILED`. Kitchen ticket requests are refused until order preparation state is recorded. The append-only application audit chain receives each print event. No workbook sheet, formula, range, approval, or protection is modified.
