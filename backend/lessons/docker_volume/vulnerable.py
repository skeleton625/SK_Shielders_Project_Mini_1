"""Public teaching exhibits representing two recorded search responses."""
EXHIBITS = {
    "guide": ("public", "예매 이용 안내.txt", "공개", "예매 내역은 내 예매 화면에서 확인하세요. 일별 정산 자료는 archive 보관함에 저장됩니다."),
    "notice": ("public", "점검 공지.txt", "공개", "일요일 오전에는 예매 서비스 점검이 진행됩니다."),
    "sample": ("archive", "예매 정산 백업.csv", "운영팀 전용 (가상)", "상영일,예매 건수,정산 예정액(원)\n2026-11-01,12,120000\n2026-11-02,8,80000"),
}


def search_example(scope, query):
    return [{"id": key, "title": title, "label": label}
            for key, (group, title, label, _) in EXHIBITS.items()
            if group == scope and query.casefold() in title.casefold()]
