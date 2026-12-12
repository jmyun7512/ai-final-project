# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py

처리 규칙은 README.md 「내가 정한 처리 규칙」을 보세요.
"""
import csv
import os

import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    with open(경로, encoding="utf-8") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0, "중복": 0}
    본_주문 = set()   # 이미 센 (날짜, 분류, 수치)

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        # 날짜 · 음식종류 · 금액이 모두 같은 행은 같은 주문이 두 번 적힌 것으로 보고 한 번만 센다
        주문 = (행[설정["날짜열"]], 분류, 값)
        if 주문 in 본_주문:
            버림["중복"] += 1
            continue
        본_주문.add(주문)

        남김.append(주문)

    return 남김, 버림


def 분류별_집계(남김, 방식):
    """분류마다 값을 하나로 모은 사전을 돌려준다.

    방식: "합계" | "건수" | "최댓값"
    """
    결과 = {}
    for 날짜, 분류, 값 in 남김:
        if 방식 == "합계":
            결과[분류] = 결과.get(분류, 0) + 값
        elif 방식 == "건수":
            결과[분류] = 결과.get(분류, 0) + 1
        elif 방식 == "최댓값":
            결과[분류] = max(결과.get(분류, 값), 값)
        else:
            raise ValueError("모르는 집계 방식: %s" % 방식)
    return 결과


def 표_출력(제목, 집계, 단위):
    """집계 사전을 값이 큰 순서로 한 줄씩 찍는다."""
    print()
    print("[%s]" % 제목)
    for 분류 in sorted(집계, key=lambda k: -집계[k]):
        print("  %-12s %10s %s" % (분류, format(집계[분류], ","), 단위))


def 전체_평균(남김):
    """남은 행 전체의 평균. 행이 없으면 None."""
    if len(남김) == 0:
        return None
    return sum(값 for 날짜, 분류, 값 in 남김) / len(남김)


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]

    표_출력("분류별 합계", 분류별_집계(남김, "합계"), 단위)
    표_출력("분류별 건수", 분류별_집계(남김, "건수"), "건")
    표_출력("분류별 최댓값", 분류별_집계(남김, "최댓값"), 단위)

    print()
    평균 = 전체_평균(남김)
    if 평균 is not None:
        print("전체 평균: %.1f %s" % (평균, 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")


def 내보내기(남김, 경로):
    """분류별 합계 · 건수 · 최댓값 · 평균을 CSV 파일로 저장한다.

    엑셀에서 바로 열어도 한글이 깨지지 않도록 utf-8-sig 로 쓴다.
    저장한 행 수(분류 개수)를 돌려준다.
    """
    합계 = 분류별_집계(남김, "합계")
    건수 = 분류별_집계(남김, "건수")
    최대 = 분류별_집계(남김, "최댓값")

    폴더 = os.path.dirname(경로)
    if 폴더:
        os.makedirs(폴더, exist_ok=True)

    with open(경로, "w", encoding="utf-8-sig", newline="") as f:
        쓰개 = csv.writer(f)
        쓰개.writerow(["분류", "합계", "건수", "최댓값", "평균"])
        for 분류 in sorted(합계, key=lambda k: -합계[k]):
            쓰개.writerow([분류, 합계[분류], 건수[분류], 최대[분류],
                          "%.1f" % (합계[분류] / 건수[분류])])
    return len(합계)


def main():
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    분석하고_출력하기(남김, 설정)

    경로 = "output/%s_결과.csv" % 설정["이름"]
    개수 = 내보내기(남김, 경로)
    print()
    print("결과 저장: %s (%d개 분류)" % (경로, 개수))


if __name__ == "__main__":
    main()
