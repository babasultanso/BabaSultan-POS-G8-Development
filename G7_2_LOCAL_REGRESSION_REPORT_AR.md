# G7.2 — تقرير الانحدار المحلي — 10 ديسمبر 2026

**الحالة: TEST ONLY / NO PRODUCTION GO**

## الاختبارات المنفذة داخل بيئة البناء

| المجموعة | النتيجة | حدود الدليل |
|---|---|---|
| Python G7 integration | 16/16 PASS | SQLite محلي وبيانات اختبار اصطناعية ومصنف V8 التجريبي المرفق |
| FEFO split allocation | PASS | تقسيم الاستهلاك على دفعات متعددة وفق تاريخ الصلاحية؛ الدفعة بلا صلاحية تأتي أخيرًا وتُعلّم للاستثناء البشري |
| Atomic shortage rollback | PASS | نقص مكوّن واحد يمنع إنشاء أي صف تحضير أو صرف جزئي |
| Pending/rejected issue reimport | PASS | لا خصم ثانٍ عند إعادة استيراد الصرف نفسه؛ الصرف المرفوض بعد التحضير يبقى محجوزًا محليًا |
| POS → V8 review-copy logic | 21 assertions PASS | Node stub؛ لا يشغّل متصفحًا حقيقيًا ولا يثبت قبول ملف XLSX في Excel |
| Local HTTP boundary | PASS | Home/POS/TimeClock/SyncCenter 200، workbook/database 404، foreign origin 403، unauthenticated orders 401 |
| POS DOM logic | PASS | Mock DOM فقط؛ ليس browser acceptance |
| TimeClock V4 | 29 assertions PASS | Mock DOM فقط |
| Clock transition logic | 6 cases PASS | منطق محلي |
| G6.6 package copy | PASS | ZIP export roundtrip test |
| G6.6 protection guard | 8 assertions PASS | فحص guard محلي |
| Monthly G6.3 | 27 checks PASS | Node logic؛ لا workbook export |
| Monthly G6.4 | 33 checks PASS | Node logic؛ لا workbook export |
| Source-generation UI handlers | 9/9 PASS | Mock DOM |
| Workbook integrity | PASS | ZIP CRC، 78 أوراق محمية، بنية وصيغ وحدود حماية عبر openpyxl |
| SHA256 | PASS | كل المسارات المحددة في SHA256SUMS.txt بعد البناء |

## القيود المفتوحة

- لم يُقبل فتح نسخة V8 الناتجة أو إعادة حسابها أو حفظها وإعادة فتحها في Excel Desktop أو Excel Online.
- لم يحدث قبول Chrome/Edge حقيقي؛ اختبارات الواجهة المشار إليها أعلاه Mock DOM/Node stubs.
- لا يُكتب قرار FEFO أو اسم المراجع تلقائيًا. الاعتماد البشري ما زال مطلوبًا.
- لا يوجد ترحيل نهائي من هذا المسار إلى Inventory/COGS/Journal/TrialBalance/DailyClose.
- لا يوجد قبول لصلاحيات Microsoft/OneDrive أو النسخ الاحتياطي السحابي أو بيئة الإنتاج.

## التوصية

يمكن مواصلة اختبار G7.2 على نسخة `test/Restaurant_V8.xlsx` فقط. لا تستبدل المصنف الأصلي، ولا تسجل مخزونًا أو مبيعات حقيقية، ولا ترفع بيانات هذا البناء إلى Excel Online باعتبارها معتمدة. أبقِ G7.1 كما هو في مجلد مستقل. **NO PRODUCTION GO.**


## متابعة Hotfix بصمة مصدر V8 بعد إنشاء الطلب

- **PASS 16/16** اختبارات Python، بما فيها تحقق واجهة لقطة POS من إعادة `source_sha256` لآخر مصنف مستورد.
- **PASS 24** تأكيد Node لمنطق POS→V8: قبول تغيير بيانات مخزون فقط عندما تبقى بصمة الكتالوج ثابتة؛ رفض اختلاف كتالوج المنتج/السعر/الوصفة؛ ورفض ملف لا يطابق آخر مصدر V8 مستورد.
- **PASS** حدود HTTP المحلية.
- **PASS** اختبارات Node الأخرى المضمنة: POS UI stub، TimeClock 29، clock، G6.6 protection/roundtrip، logic، G6.3 27، G6.4 33، source generation 9/9.
- لا تمثل اختبارات DOM/Node قبول متصفح حقيقي. لم يكتمل فحص `verify_package.py` الكامل في بيئة البناء بسبب انتهاء مهلة التنفيذ؛ مصنفات clean/test لم تُعدّل في هذا الإصلاح.
- **NO PRODUCTION GO**: قبول Chrome/Edge وExcel Desktop/Online ومراجعة FEFO البشرية والإغلاق المحاسبي ما زالت مفتوحة.
