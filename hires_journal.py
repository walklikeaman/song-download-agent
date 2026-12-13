"""Refresh the Hi-Res gap journal from real archive files and verified catalog evidence."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def sync(archive):
    ledger = archive / 'hires-journal.json'
    if not ledger.exists():
        return
    data = json.loads(ledger.read_text())
    files = {p.stem: p for p in archive.rglob('*.flac')
             if not any(s.startswith('.') for s in p.relative_to(archive).parts)}
    downloads = {}
    attempts = {}
    attempt_path = archive / 'attempts.jsonl'
    if attempt_path.exists():
        for line in attempt_path.read_text().splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            attempts.setdefault(row.get('id'), []).append(row)
    for line in (archive / 'downloads.jsonl').read_text().splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        downloads[row.get('id')] = row
    for entry in data['entries']:
        path = files.get(entry['track_id'])
        entry['file'] = str(path) if path else None
        if path:
            audio = json.loads(subprocess.check_output([
                'ffprobe', '-v', 'error', '-select_streams', 'a:0',
                '-show_entries', 'stream=bits_per_raw_sample,sample_rate',
                '-of', 'json', str(path)]))['streams'][0]
            entry['saved_bits'] = int(audio['bits_per_raw_sample'])
            entry['saved_rate'] = int(audio['sample_rate'])
        else:
            entry['saved_bits'] = entry['saved_rate'] = None
        row = downloads.get(entry['track_id'], {})
        entry['saved_source'] = row.get('source')
        entry['download_service'] = row.get('service')
        entry['recent_hires_attempts'] = [a for a in attempts.get(entry['track_id'], [])
                                         if 'qobuz.com/' in a.get('source', '')][-10:]
        if not path:
            entry['status'] = 'file_missing'
        elif not entry.get('replacement_approved', True):
            entry['status'] = 'version_check'
        elif entry['saved_bits'] >= entry['hires_bits'] and entry['saved_rate'] >= entry['hires_rate']:
            entry['status'] = 'resolved'
        else:
            entry['status'] = 'open'
    temporary = ledger.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    temporary.replace(ledger)
    lines = ['# Журнал пропущенного Hi-Res', '',
             'Создан: 22 ноября 2026. Качество сохранённых файлов автоматически сверяется с реальными FLAC после каждого запуска загрузчика.', '',
             'Это журнал разницы качества, а не утверждение, что любая 24-битная версия имеет тот же мастеринг. Другой мастеринг или неподтверждённая версия не заменяют файл автоматически.', '',
             '## Открытые записи', '',
             '| Исполнитель — песня | Альбом | Сохранено | Найдено Hi-Res | Источник Hi-Res | Последняя проверка |',
             '|---|---|---|---|---|---|']
    def quality(bits, rate):
        return 'нет файла' if bits is None else f'{bits} бит / {rate / 1000:g} кГц'
    for entry in data['entries']:
        if entry['status'] != 'open':
            continue
        lines.append(f"| {entry['artist']} — {entry['title']} | {entry['album']} | {quality(entry['saved_bits'], entry['saved_rate'])} | {quality(entry['hires_bits'], entry['hires_rate'])} | [Qobuz]({entry['catalog_url']}) | {entry['catalog_checked_at']} |")
    lines += ['', '## Подробности и причины', '']
    labels = {'open': 'Hi-Res пока не сохранён', 'version_check': 'нужно проверить версию',
              'resolved': 'качество обновлено', 'file_missing': 'исходный файл отсутствует'}
    for entry in data['entries']:
        lines += [f"### {entry['artist']} — {entry['title']}", '',
                  f"- Статус: **{labels[entry['status']]}**.",
                  f"- Сохранено: **{quality(entry['saved_bits'], entry['saved_rate'])}**; исходный сервис: [Amazon Music]({entry['saved_source']}); загрузчик: {entry['download_service']}.",
                  f"- Найдено: **{quality(entry['hires_bits'], entry['hires_rate'])}**, [релиз Qobuz]({entry['catalog_url']}); проверено {entry['catalog_checked_at']}.",
                  f"- Почему Hi-Res не сохранён: {entry['reason']}",
                  f"- Версия / мастеринг: {entry['version_note']}",
                  f"- Следующее действие: {entry['next_action']}"]
        if entry['file']:
            lines.append(f"- Оригинал: [{Path(entry['file']).name}](<{entry['file']}>).")
        for attempt in entry['recent_hires_attempts']:
            error = ' '.join(attempt.get('error', '').split())[:600]
            lines.append(f"- Попытка {attempt.get('at')}: {attempt.get('service')}, регион {attempt.get('country', 'не записан')}; [источник]({attempt.get('source')}); ошибка: {error}")
        lines.append('')
    lines += ['## Как вести журнал', '',
              '- Когда найден релиз 24 бит, а сохранён файл 16 бит, добавлять запись с точной ссылкой, качеством и датой проверки в `Music Archive/hires-journal.json`, затем запускать `python3 hires_journal.py`.',
              '- Фиксировать попытку загрузки: дату, сервис, загрузчик, регион и дословную ошибку. Не подменять неизвестную причину предположением.',
              '- Другой сингл, микс или мастеринг отмечать отдельно до проверки записи; не переименовывать их в альбомную версию без подтверждения.',
              '- После получения Hi-Res запись сохранять в истории со статусом «качество обновлено».',
              '- 16 бит / 48 кГц обозначать именно так: это не стандарт CD 16 бит / 44,1 кГц.', '']
    (ROOT / 'HIRES-JOURNAL.md').write_text('\n'.join(lines))
    print('Hi-Res journal: ' + ', '.join(f'{status}={sum(e["status"] == status for e in data["entries"])}'
          for status in ['open', 'version_check', 'resolved', 'file_missing']))

if __name__ == '__main__':
    sync(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'Music Archive')
