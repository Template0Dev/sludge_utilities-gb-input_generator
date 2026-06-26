# Gradient Boosting Model Learning Dataset Preparation App

This utility prepares learning datasets for gradient boosting models, coping with image mapping, augmentation, and dataset merging.

## Input Folder

The input folder defaults to `input`. Set a different existing folder in the `[dataset]` section of `config.toml`:

```toml
[dataset]
input_folder = "path/to/input"
```

If the value is missing, empty, not a string, or does not point to an existing directory, the application uses `input`.

## Empty and Not-Available Values (`na_values`)

By default, the dataset generator automatically replaces empty or not-available values (e.g., `"-"` or `""`) in the dataset with `NaN` (`np.nan`). This behavior is highly recommended for proper machine learning model training.

### Configuration
You can configure this behavior in `config.toml` under the `[dataset]` block:

```toml
[dataset]
# Enable/disable replacing empty/not-available values with NaN (default: true)
replace_nan = true

# The list of specific cell values that are considered not-available/empty (na_values)
values_to_replace = ["-", ""]
```

### CLI Support
When running the dataset generator command-line subcommand `generate`, you can override this behavior using the following flags:
- `--replace-nan`: Force replacement of empty/not-available values with NaN.
- `--no-replace-nan`: Keep original empty/not-available values (e.g., keep `"-"` as string dtypes).

### Interactive Mode
When running in interactive console mode (`uv run python -m gb_input_generator.app init-session`), you will be prompted to confirm if you want to replace these values with NaN during dataset generation. You can also view and toggle this setting in the Configuration menu (Option 3).
