"""Assignment Section 8 applicability for the assigned G6 method."""
import pandas as pd
from .schemas import SCHEMAS
from .settings import OUTPUT

NOTE = ('Section 8 assigns reference ablations to Lasso, SVR, LightGBM, LSTM, '
        'Transformer, Voting and ARIMA-WOA-LSTM. G6 Extra Trees is outside that list. '
        'ablation.csv therefore has the required schema and no performance rows. '
        'G6 training-size, outlier and hyperparameter sensitivity are measured '
        'separately in results.csv. Cross-group reference results are unavailable.')


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(columns=SCHEMAS['ablation'].split()).to_csv(OUTPUT / 'ablation.csv', index=False)
    print(NOTE)


if __name__ == '__main__':
    main()
