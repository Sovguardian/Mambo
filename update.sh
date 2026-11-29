#!/usr/bin/env bash
# Mambo: version info. Updates now come from GitHub inside the app (Settings > About).
cd "$(dirname "$0")"
ver=$(grep -oP '__version__\s*=\s*"\K[^"]+' mambo/__init__.py 2>/dev/null || true)
echo "Mambo ${ver:-?}"
echo "Обновление: «Настройки → О приложении → Обновить сейчас» (или галочка «Автообновление»)."
echo "Вручную: распакуй новый zip поверх этой папки (mambo/custom/ и run.bat не трогай)."
