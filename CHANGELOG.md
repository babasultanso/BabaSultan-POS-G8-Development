# G7.1 hardening patch — 10 ديسمبر 2026 — TEST ONLY

- أُغلق اتصال SQLite الذي كان يظل مفتوحًا بعد فحص قاعدة بيانات النسخة الاحتياطية المستعادة.
- أصبح استهلاك الوصفة الذي بدأ عند `ORDER_KITCHEN` يبقى محسوبًا حتى إذا انتقل الطلب لاحقًا إلى `CANCEL_REVIEW`، بدل تحرير الكمية بمجرد تغير الحالة.
- أضيف اختباران مانعان للرجوع ومشغل `engineering/run_g7_tests.py` لإعادة الفحوص من جذر الحزمة.
- لم تتغير ملفات Excel الأربعة أو سياسة الدفع أو المحاسبة. FEFO والترحيل الفعلي والمتصفح وExcel Online ما زالت مفتوحة. NO PRODUCTION GO.

# G7 continuation — 30 نوفمبر 2026 — TEST ONLY

- HELD now supports revision checked editing and atomic submission with frozen price and recipe. Order history and shift totals use Mogadishu dates and complete paginated records; held and cancelled orders do not inflate sales.
- Recorded payments require cancellation review rather than direct cancellation. Pending returns cannot be duplicated; cancelled orders stay outside the V8 review copy. Kitchen printing is guarded by preparation state.
- Isolated LibreOffice recalculation of clean/test V8 and Payroll passed without formula error cells. No operational workbook bytes changed. Browser and Excel Online acceptance remain blocked.
- Expanded synthetic Python/Node/UI stub regression and refreshed final reports. NO PRODUCTION GO.

## Earlier releases

# TimeClock V4 extension — TEST ONLY

واجهة الموظف الثلاثية جزئيًا، تخطيط ومراجعة التصحيحات، سجل التدقيق، نقل لقطة محلية إلى SyncCenter، مشغل localhost، اختبارات Node جديدة. جميع XLSX محفوظة دون تغيير. اقرأ TC_V4_STATUS_AR.md.

---

# التغييرات من G6.5 إلى G6.6

- حماية 50 ورقة V8 و28 ورقة Payroll Master وبنية المصنفين في `clean` و`test`، مع قفل جميع الصيغ والسجلات الموجودة وفتح خلايا مسودة محددة فقط في الصفوف الفارغة.
- إبقاء حالات الاعتماد والتأكيد وملفات السياسات والعقود والحضور الخام مقفلة. خريطة 78 ورقة ونتائج الحدود في التقارير.
- شرط في SyncCenter يمنع إنتاج نسخة من مصدر بلا حماية بنية وأوراق مستهدفة؛ الكتابة تظل مسودة `معلق`، مع فحص المصدر/السعة/التكرار الموروث. TimeClock بلا تعديل.
- تصحيح ست رسائل إرشاد تشغيلية قديمة؛ إعادة حالة `G3Access!D9=OPEN` بعد اكتشاف أثر عدّاد الجاهزية وإعادة الحساب بنجاح.
- إعادة حساب مقارنة شاملة لـ78 ورقة، وثلاث حالات G6.5 على نسخ محمية، وحدود الخلايا، وانحدار Node، ونسخ ZIP محلي، ونسخ احتياطي واستعادة بالبصمة.
- الموافقات وExcel Online وحسابات Microsoft والمطابقة المصرفية واستعادة OneDrive ما زالت مفتوحة؛ لا GO.
# G7 unified local RC — 27 نوفمبر 2026

- أضيف POS وHome بثلاث لغات، وحفظ محلي SQLite بأدوار وسجل مترابط. الأسعار والوصفات المعتمدة تأتي من V8، ولا منتج تجريبي داخل clean.
- أضيفت حالات الطلب والدفع المنفصلة، الدفع الجزئي، سجل الوردية، إيصال وتذكرة مطبخ، تعليق وإلغاء ومرتجع للمراجعة، ومنع التكرار والرصيد والمخزون المحلي المتاح مبدئيا.
- أضيفت إلى SyncCenter لقطة POS ببصمة وفحص الحساب والوصفة والتعارض والسعة ونسخة V8 للمراجعة؛ منطق TimeClock وPayroll السابق باق.
- يخدم START_LOCAL.py أربع واجهات فقط مع عزل test/clean ومنع عرض الملفات الخاصة عبر HTTP؛ نسخة POS خاصة يومية واستعادة في مجلد فارغ.
- بقيت الأربع XLSX مطابقة للمصدر بايتا. أزيل الموظف التجريبي الافتراضي من تهيئة TimeClock النظيفة؛ لا تغيير لعقد الأحداث. اختبارات Python وNode ومقارنة بنية المصنفات مرفقة.
- بوابات المتصفح الفعلي وExcel Online والربط المخزني الكامل بقيت PARTIAL/BLOCKED؛ NO PRODUCTION GO.

## سجل G6.6 التاريخي أدناه

