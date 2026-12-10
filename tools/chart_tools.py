"""도구 3 (역할 A): 추천 식당 가격·리본 비교 차트 생성."""
from datetime import datetime
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "restaurants.csv"
CHART_DIR = BASE_DIR / "outputs" / "charts"


def _configure_korean_font() -> None:
    """실행 OS(Windows/Mac/Linux)에 설치된 한글 폰트를 자동으로 등록 및 지정합니다."""
    system_font_paths = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
        "C:/Windows/Fonts/malgun.ttf",
        "/System/Library/Fonts/Supplemental/AppleGothic.ttf",
    ]
    for fp in system_font_paths:
        if Path(fp).exists():
            try:
                font_manager.fontManager.addfont(fp)
                prop = font_manager.FontProperties(fname=fp)
                plt.rcParams["font.family"] = prop.get_name()
                plt.rcParams["axes.unicode_minus"] = False
                return
            except Exception:
                pass

    candidates = [
        "NanumGothic",
        "Malgun Gothic",
        "AppleGothic",
        "Noto Sans CJK KR",
        "Noto Sans CJK JP",
        "DejaVu Sans",
    ]
    installed = {f.name for f in font_manager.fontManager.ttflist}
    for font_name in candidates:
        if font_name in installed:
            plt.rcParams["font.family"] = font_name
            break
    plt.rcParams["axes.unicode_minus"] = False


def create_price_comparison_chart(
    restaurant_ids: list[str],
    compare_district: str | None = None,
    chart_type: str = "bar_with_avg",
) -> dict:
    """추천 식당들과 지역 전체 평균 가격/리본 수를 비교하는 PNG 차트를 생성합니다."""
    try:
        if not restaurant_ids or not (1 <= len(restaurant_ids) <= 10):
            return {
                "ok": False,
                "data": None,
                "error": "restaurant_ids는 1~10개의 식당 ID 리스트여야 합니다.",
            }

        if chart_type not in ("bar_with_avg", "ribbon_scatter"):
            return {
                "ok": False,
                "data": None,
                "error": "chart_type은 'bar_with_avg' 또는 'ribbon_scatter'만 지원합니다.",
            }

        if not DATA_PATH.exists():
            return {"ok": False, "data": None, "error": f"데이터 파일이 없습니다: {DATA_PATH}"}

        df = pd.read_csv(DATA_PATH)
        selected = df[df["restaurant_id"].isin(restaurant_ids)]
        if selected.empty:
            return {
                "ok": False,
                "data": None,
                "error": f"일치하는 식당 ID를 찾지 못했습니다: {restaurant_ids}",
            }

        scope_df = df[df["district"] == compare_district] if compare_district else df
        if scope_df.empty:
            scope_df = df
            scope_name = "전체"
        else:
            scope_name = compare_district if compare_district else "전체"

        scope_avg = float(np.mean(scope_df["avg_price_krw"].to_numpy(dtype=float)))
        sel_avg = float(np.mean(selected["avg_price_krw"].to_numpy(dtype=float)))

        _configure_korean_font()
        CHART_DIR.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:18]
        out_path = CHART_DIR / f"chart_{chart_type}_{timestamp}.png"

        fig, ax = plt.subplots(figsize=(8.2, 4.8))

        if chart_type == "bar_with_avg":
            labels = [f"{r['name']}\n(리본 {r['ribbons']})" for _, r in selected.iterrows()]
            values = selected["avg_price_krw"].to_numpy(dtype=float)
            bars = ax.bar(labels, values, color="#2E6F95", width=0.52)
            ax.axhline(
                scope_avg,
                color="#D9534F",
                linestyle="--",
                linewidth=1.8,
                label=f"{scope_name} 평균 ({int(round(scope_avg)):,}원)",
            )
            max_y = max(float(np.max(values)), scope_avg) * 1.18
            ax.set_ylim(0, max_y)
            for bar, val in zip(bars, values):
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    val + max_y * 0.02,
                    f"{int(val):,}원",
                    ha="center",
                    va="bottom",
                    fontsize=9,
                )
            title = f"{scope_name} 블루리본 추천 식당 vs 평균 가격 비교"
            ax.set_ylabel("1인 평균 가격 (원)")
            ax.legend()
        else:
            ax.scatter(
                scope_df["ribbons"],
                scope_df["avg_price_krw"],
                color="#B0BEC5",
                s=70,
                alpha=0.8,
                label=f"{scope_name} 기타 식당",
            )
            ax.scatter(
                selected["ribbons"],
                selected["avg_price_krw"],
                color="#E65100",
                s=115,
                label="추천 후보",
                zorder=5,
            )
            for _, r in selected.iterrows():
                ax.annotate(
                    r["name"],
                    (r["ribbons"], r["avg_price_krw"]),
                    textcoords="offset points",
                    xytext=(6, 4),
                    fontsize=9,
                )
            ax.set_xticks([1, 2, 3])
            ax.set_xlabel("블루리본 수")
            ax.set_ylabel("1인 평균 가격 (원)")
            title = f"{scope_name} 블루리본 수 vs 1인 평균 가격 분포"
            ax.legend()

        ax.set_title(title)
        ax.grid(axis="y", linestyle=":", alpha=0.5)
        plt.tight_layout()
        fig.savefig(out_path, dpi=150)
        plt.close(fig)

        diff = int(round(sel_avg - scope_avg))
        if diff < 0:
            diff_text = f"{abs(diff):,}원 낮습니다"
        elif diff > 0:
            diff_text = f"{diff:,}원 높습니다"
        else:
            diff_text = "동일합니다"
        caption = (
            f"추천 후보 {len(selected)}곳의 1인 평균 가격({int(round(sel_avg)):,}원)은 "
            f"{scope_name} 평균({int(round(scope_avg)):,}원)보다 {diff_text}."
        )

        rel_path = out_path.relative_to(BASE_DIR).as_posix()
        return {
            "ok": True,
            "data": {
                "chart_path": rel_path,
                "chart_type": chart_type,
                "title": title,
                "caption": caption,
            },
            "error": None,
        }
    except Exception as exc:
        return {"ok": False, "data": None, "error": f"차트 생성 중 오류 발생: {exc}"}
