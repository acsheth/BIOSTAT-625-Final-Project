"""Print a summary of held-out errors from the saved analysis outputs."""
from pathlib import Path
import pandas as pd

HERE=Path(__file__).resolve().parent


def main():
    m=pd.read_csv(HERE/'outputs'/'model_metrics.csv')
    g=pd.read_csv(HERE/'outputs'/'paired_comparisons.csv')
    def mae(fs,model):
        return m[(m.feature_set==fs)&(m.model==model)].mae.iloc[0]
    adm=mae('admission','random_forest')
    full=mae('full_encounter','random_forest')
    med=mae('admission','median_baseline')
    gap=g[(g.model=='random_forest')&(g.comparison=='admission minus full_encounter')].iloc[0]
    print(f"Training-median baseline MAE: {med:.4f} days")
    print(f"Random forest MAE: admission {adm:.4f}, full encounter {full:.4f} days")
    print(f"Paired MAE reduction: {adm-full:.4f} days "
          f"(95% interval {gap.ci_low:.4f} to {gap.ci_high:.4f})")


if __name__ == "__main__":
    main()
