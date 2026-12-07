============================================================
 사주 ML 최종판 — 이 폴더만 사용하세요
============================================================

1) 압축 해제 후 폴더 전체를 복사
   예: C:\Users\nae\Desktop\saju_ml

2) START.bat 더블클릭
   - 패키지 설치
   - 학습 (이미 rules 있으면 생략)
   - 웹앱 실행

또는 수동:
   pip install -r requirements.txt
   pip install sajupy lunardate
   python run_all.py
   streamlit run app.py

재학습만:
   python run_all.py --force

중요:
  - 반드시 이 폴더 안의 run_all.py 를 실행
  - saju_ml 하위 폴더를 삭제/이동하지 말 것
============================================================
