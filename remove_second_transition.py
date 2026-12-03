from pathlib import Path
import re

p = Path("landing.html")
html = p.read_text(encoding="utf-8")

# 1. Xóa CSS của #miq-transition-curtain
html = re.sub(r'/\* =+ PAGE TRANSITION OVERLAY =+ \*/.*?#miq-transition-curtain\.active \{[^}]*\}', '', html, flags=re.DOTALL)

# 2. Xóa thẻ HTML <div id="miq-transition-curtain">...</div>
html = re.sub(r'<!-- =+ 2\. PAGE TRANSITION CURTAIN =+ -->.*?</div>\s*\n', '', html, flags=re.DOTALL)

# 3. Gỡ bỏ sự kiện onclick="showCurtainOnly()" trên các nút Khám phá ngay để chuyển thẳng sang workspace
html = html.replace(' onclick="showCurtainOnly()"', '')
html = re.sub(r'function showCurtainOnly\(\) \{[^}]*\}\s*', '', html)

p.write_text(html, encoding="utf-8")
print("REMOVED_SECOND_TRANSITION")
