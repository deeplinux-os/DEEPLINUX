# 4T-ENGAGE — مساحة العمل

كل تقييم في مجلد: العميل، النطاق المحمي، الأهداف، الدليل، التقارير.

    ‏4t-engage new acme-web --client "Acme" --scope 10.10.0.0/24
    ‏4t-engage authorise acme-web --by "الاسم" --document "مرجع التصريح"
    ‏4t-engage run acme-web nmap -sV 10.10.0.5
    ‏4t-engage evidence acme-web

## الحدود
أي أمر على هدف بره النطاق بيترفض قبل التنفيذ، مش تحذير.
