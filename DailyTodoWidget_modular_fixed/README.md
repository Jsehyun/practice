# DailyTodoWidget - modular version

## 실행

PowerShell에서 이 폴더로 이동한 뒤:

```powershell
python -m pip install -r requirements.txt
python main.py
```

가상환경을 사용한다면 먼저 `.venv\Scripts\activate`를 실행하세요.

## 구조

- `main.py`: 프로그램 시작점
- `todo_widget.py`: 전체 위젯 조립
- `config/`: 상수
- `data/`: JSON 저장/불러오기
- `features/`: 일반 할 일 / 일정 / 연속 달성 기능
- `ui/`: 공통 UI / 달력 / 행 / 삭제 대화상자

## Git 권장 흐름

```powershell
git switch main
git pull
git switch -c feature/calendar
# 수정
git add .
git commit -m "fix: 달력 기능 수정"
git push -u origin feature/calendar
```
