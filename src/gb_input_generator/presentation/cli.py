"""
CLI module.
Presentation layer.
"""

import os
import shutil
import sys
from typing import List, Optional
import typer
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table

from gb_input_generator.domain.models.config import Config, DatasetConfig, ImagesConfig, AugmentationConfig
from gb_input_generator.domain.services.input_folder import DEFAULT_INPUT_FOLDER, resolve_input_folder
from gb_input_generator.presentation.rich_logger import RichLogger
from gb_input_generator.application.interfaces.dataset_exporter_factory import DatasetExporterFactory
from gb_input_generator.application.use_cases.export_dataset import ExportDatasetUseCase
from gb_input_generator.application.use_cases.generate_dataset import GenerateDatasetUseCase
from gb_input_generator.application.use_cases.merge_datasets import MergeDatasetsUseCase
from gb_input_generator.application.use_cases.pack_artifacts import PackArtifactsUseCase
from gb_input_generator.infrastructure.storage.toml_config_processor import TOMLConfigProcessor
from gb_input_generator.infrastructure.storage.excel_dataset_reader import ExcelDatasetReader
from gb_input_generator.infrastructure.storage.joblib_dataset_processor import JoblibDatasetProcessor
from gb_input_generator.infrastructure.storage.csv_dataset_exporter import CsvDatasetExporter
from gb_input_generator.infrastructure.storage.local_image_storage import LocalImageStorage
from gb_input_generator.infrastructure.storage.zip_archive_service import ZipArchiveService


app = typer.Typer(
    help="Gradient Boosting Model Learning Dataset Preparation App",
    no_args_is_help=True
)

console = Console()

DEFAULT_RENAME_MAPPING = {
    "ID Скважины": "well_id",
    "№ прибора": "device_no",
    "Начало интервала": "interval_start",
    "Конец интервала": "interval_end",
    "Песчаник в шламе": "sandstone_sludge",
    "Алевролит в шламе": "siltstone_sludge",
    "Аргиллит в шламе": "argillite_sludge",
    "Радиолярит в шламе": "radiolarite_sludge",
    "Уголь в шламе": "coal_sludge",
    "звестняк в шламе": "limestone_sludge",
    "Глина в шламе": "clay_sludge",
    "Прочее в шламе": "other_sludge",
    "Балл ЛБА": "lba_score",
    "Цвет ЛБА": "lba_color",
    "Тип ЛБА": "lba_type",
    "Удельная нефтенасыщенность": "oil_saturation",
    "Гранулы >0,2 (мм)": "granules_gt_02",
    "Гранулы 0,2-0,4 (мм)": "granules_02_04",
    "Гранулы <0,04 (мм)": "granules_lt_004",
    "Кальцит по карбонатометрии": "calcite_carbonatometry",
    "Доломит по карбонатометрии": "dolomite_carbonatometry",
    "Н.О. по карбонатометрии": "insoluble_carbonatometry",
    "Сумма УВ": "total_hc",
    "Литологическое описание": "lithological_description",
    "Оценка насыщения": "saturation_estimate"
}


def get_services(logger: RichLogger):
    """Dependency injection helper."""
    toml_processor = TOMLConfigProcessor()
    excel_reader = ExcelDatasetReader()
    local_storage = LocalImageStorage()
    zip_service = ZipArchiveService()
    csv_exporter = CsvDatasetExporter()
    joblib_exporter = JoblibDatasetProcessor()

    exporter_factory = DatasetExporterFactory({
        "csv": csv_exporter,
        "parquet": joblib_exporter
    })

    export_use_case = ExportDatasetUseCase(exporter_factory)

    generate_use_case = GenerateDatasetUseCase(
        dataset_reader=excel_reader,
        image_storage=local_storage,
        export_use_case=export_use_case,
        logger=logger
    )

    merge_use_case = MergeDatasetsUseCase(
        export_use_case=export_use_case,
        logger=logger
    )

    pack_use_case = PackArtifactsUseCase(
        archive_service=zip_service,
        logger=logger
    )

    return toml_processor, generate_use_case, merge_use_case, pack_use_case


def clear_directory(path: str) -> None:
    """Utility to clear a directory of files and subfolders, keeping .gitkeep."""
    if not os.path.exists(path):
        return
    for item in os.listdir(path):
        if item == ".gitkeep":
            continue
        item_path = os.path.join(path, item)
        if os.path.isdir(item_path):
            shutil.rmtree(item_path)
        else:
            os.remove(item_path)


def check_directory_empty(path: str) -> bool:
    """Utility to check if directory has files besides .gitkeep."""
    if not os.path.exists(path):
        return True
    files = [f for f in os.listdir(path) if f != ".gitkeep"]
    return len(files) == 0


def ensure_default_mapping(config: Config, toml_processor: TOMLConfigProcessor, config_path: str) -> None:
    """Initializes the config file with the default 25 column rename mapping if empty."""
    if not config.dataset.rename_mapping:
        config.dataset.rename_mapping = dict(DEFAULT_RENAME_MAPPING)
        toml_processor.save(config, config_path)


@app.command(help="Start the interactive dashboard/session.")
def init_session(config_path: str = "config.toml"):
    """Interactive CLI menu entrypoint."""
    logger = RichLogger(console)
    logger.info("Initializing interactive console session")

    toml_processor, generate_use_case, merge_use_case, pack_use_case = get_services(logger)

    # Load configuration
    config = toml_processor.load(config_path)
    ensure_default_mapping(config, toml_processor, config_path)

    output_dir = "output"
    artifacts_dir = "artifacts"

    while True:
        console.print()
        console.print(Panel.fit(
            "[bold cyan]GB Dataset Generator - Interactive Session[/bold cyan]\n"
            "[green]1. Generate Dataset[/green] (CSV & Parquet, Image Copying)\n"
            "[green]2. Merge Separate Datasets into One[/green]\n"
            "[green]3. Configure Application Settings[/green]\n"
            "[green]4. Save Processed Dataset to Artifacts[/green] (ZIP)\n"
            "[red]5. Close Application[/red]",
            border_style="cyan"
        ))

        choice = Prompt.ask("Choose option", choices=["1", "2", "3", "4", "5"])

        if choice == "1":
            # Prompt for subfolder
            subfolder_run = Prompt.ask("Enter subfolder for this run (leave empty for root)", default="")
            input_folder = resolve_input_folder(config.dataset.input_folder)
            if input_folder != config.dataset.input_folder:
                logger.warning(
                    f"Input folder '{config.dataset.input_folder}' is invalid; using '{input_folder}'"
                )
            run_input_base = os.path.join(input_folder, subfolder_run) if subfolder_run else input_folder
            run_output_base = os.path.join("output", subfolder_run) if subfolder_run else "output"

            # Check if output is empty
            if not check_directory_empty(run_output_base):
                clear = Confirm.ask(
                    f"[bold yellow]Output directory '{run_output_base}' is not empty. Clear previous files before proceeding?[/bold yellow]"
                )
                if clear:
                    clear_directory(run_output_base)
                    logger.info(f"Cleared output directory: {run_output_base}")

            # Check if Excel file path is valid, prompt if missing
            excel_filename = os.path.basename(config.dataset.excel_file_name)
            excel_path = os.path.join(run_input_base, excel_filename)
            while not os.path.exists(excel_path):
                console.print(f"[bold red]Excel input file not found at: {excel_path}[/bold red]")
                change = Confirm.ask("Would you like to specify a new Excel path for this run?")
                if change:
                    excel_path = Prompt.ask("Enter Excel file path")
                else:
                    console.print("[yellow]Returning to main menu.[/yellow]")
                    break
            else:
                try:
                    # Prompt for temporary augmentation overrides if disabled in config
                    aug_cfg = config.dataset.augmentation
                    original_enabled = aug_cfg.enabled
                    original_ratio = aug_cfg.ratio

                    augment = Confirm.ask("Enable dataset image augmentation for this run?", default=original_enabled)
                    if augment:
                        ratio = int(Prompt.ask("Enter amount of augmented images per real one", default=str(original_ratio)))
                        aug_cfg.enabled = True
                        aug_cfg.ratio = ratio
                    else:
                        aug_cfg.enabled = False

                    rep_nan = Confirm.ask("Replace empty/not-available (e.g. '-') values with NaN?", default=config.dataset.replace_nan)

                    # Run generation
                    ignored = generate_use_case.execute(
                        excel_path=excel_path,
                        sheet_name=config.dataset.excel_target_sheet,
                        config=config,
                        output_dir="output",
                        subfolder=subfolder_run,
                        replace_nan=rep_nan
                    )

                    # Restore configuration defaults
                    aug_cfg.enabled = original_enabled
                    aug_cfg.ratio = original_ratio

                    # Print summary of ignored columns
                    if ignored:
                        table = Table(title="Ignored Columns Summary", show_header=True, header_style="bold yellow")
                        table.add_column("Column Header (Ignored)", style="dim")
                        for col in ignored:
                            table.add_row(col)
                        console.print(table)
                    else:
                        console.print("[bold green]Success: All columns in the Excel sheet were mapped and generated![/bold green]")
                except Exception as e:
                    logger.error(f"Failed to generate dataset: {e}")

        elif choice == "2":
            # Merge datasets
            if not os.path.exists(output_dir):
                console.print("[bold red]Output directory does not exist yet. Please generate datasets first.[/bold red]")
                continue

            # Scan output/ for subfolders containing csv/parquet files
            subfolders = set()
            for item in os.listdir(output_dir):
                item_path = os.path.join(output_dir, item)
                if os.path.isdir(item_path):
                    # Skip standard top-level image directories if they exist in output/ directly
                    if item in (config.dataset.images.images_sludge_folder,
                                config.dataset.images.images_lba_folder,
                                config.dataset.images.images_sludge_augmented_folder,
                                config.dataset.images.images_lba_augmented_folder):
                        continue
                    # Check if this subfolder or any of its subfolders contains csv/parquet
                    has_dataset = False
                    for root, _, filenames in os.walk(item_path):
                        if any(f.endswith((".csv", ".parquet")) for f in filenames):
                            has_dataset = True
                            break
                    if has_dataset:
                        subfolders.add(item)
            subfolders = sorted(list(subfolders))

            if not subfolders:
                console.print("[bold red]No subfolders containing CSV or Parquet files were found in output/.[/bold red]")
                continue

            console.print("[bold cyan]Found subfolders with datasets:[/bold cyan]")
            for idx, sub in enumerate(subfolders, 1):
                console.print(f"  {idx}. {sub}")

            selections = Prompt.ask(
                "Enter subfolder numbers to merge (comma separated, e.g. 1,2) or 'all' to select all"
            )

            selected_subfolders = []
            if selections.lower() == "all":
                selected_subfolders = subfolders
            else:
                try:
                    indices = [int(x.strip()) - 1 for x in selections.split(",") if x.strip()]
                    selected_subfolders = [subfolders[i] for i in indices if 0 <= i < len(subfolders)]
                except Exception:
                    console.print("[bold red]Invalid selections. Merge cancelled.[/bold red]")
                    continue

            if not selected_subfolders:
                console.print("[bold red]No valid subfolders selected. Merge cancelled.[/bold red]")
                continue

            merge_list = []
            for sub in selected_subfolders:
                sub_path = os.path.join(output_dir, sub)
                for root, _, filenames in os.walk(sub_path):
                    for f in filenames:
                        if f.endswith((".csv", ".parquet")):
                            merge_list.append(os.path.join(root, f).replace("\\", "/"))
            merge_list = sorted(merge_list)

            if not merge_list:
                console.print("[bold red]No CSV or Parquet files found in the selected subfolders. Merge cancelled.[/bold red]")
                continue

            # Prompt for where to save the merged result
            save_subfolder = Prompt.ask("Enter subfolder to save merged dataset into (leave empty for output root)", default="")
            target_output_dir = os.path.join(output_dir, save_subfolder) if save_subfolder else output_dir

            base_name = Prompt.ask("Enter base name for merged dataset", default="merged_metadata")
            drop_dups = Confirm.ask("Drop duplicate records?", default=True)
            copy_imgs = Confirm.ask("Copy referenced images to merged folder?", default=True)
            try:
                merge_use_case.execute(merge_list, target_output_dir, base_name, drop_duplicates=drop_dups, copy_images=copy_imgs)
                console.print(f"[bold green]Merged dataset created: {target_output_dir}/{base_name}.csv and .parquet[/bold green]")
            except Exception as e:
                logger.error(f"Failed to merge datasets: {e}")

        elif choice == "3":
            # Configuration settings menu
            while True:
                console.print()
                table = Table(title="Current Settings", show_header=True, header_style="bold green")
                table.add_column("Property", style="bold cyan")
                table.add_column("Value")
                table.add_row("Input Folder", config.dataset.input_folder)
                table.add_row("Excel File Name", config.dataset.excel_file_name)
                table.add_row("Excel Target Sheet", config.dataset.excel_target_sheet)
                table.add_row("Sludge Image Prefix", config.dataset.images.sludge_file_name_mapping)
                table.add_row("LBA Image Prefix", config.dataset.images.lba_file_name_mapping)
                table.add_row("Sludge Image Folder", config.dataset.images.images_sludge_folder)
                table.add_row("LBA Image Folder", config.dataset.images.images_lba_folder)
                table.add_row("Sludge Augmented Folder", config.dataset.images.images_sludge_augmented_folder)
                table.add_row("LBA Augmented Folder", config.dataset.images.images_lba_augmented_folder)
                table.add_row("Augmentation Enabled", str(config.dataset.augmentation.enabled))
                table.add_row("Augmentation Ratio (per real)", str(config.dataset.augmentation.ratio))
                table.add_row("Augmentation: Rotate / Crop", f"Rotate={config.dataset.augmentation.enable_rotate} / Crop={config.dataset.augmentation.enable_crop}")
                table.add_row("Replace NaN", str(config.dataset.replace_nan))
                table.add_row("Values to Replace", str(config.dataset.values_to_replace))
                table.add_row("Compression Algorithm", config.dataset.compression_algorithm)
                table.add_row("Compression Level", str(config.dataset.compression_level))
                table.add_row("Mapped Columns Count", str(len(config.dataset.rename_mapping)))
                console.print(table)

                console.print(
                    "[bold yellow]Config Menu:[/bold yellow]\n"
                    "  1. Edit Excel file path\n"
                    "  2. Edit Target Sheet name\n"
                    "  3. Edit Image Prefixes\n"
                    "  4. Edit Rename Mappings (Columns)\n"
                    "  5. Edit Augmentation Settings\n"
                    "  6. Edit Image Folder Names\n"
                    "  7. Toggle Replace NaN setting\n"
                    "  8. Edit Compression Settings\n"
                    "  9. Edit Input Folder\n"
                    "  10. Return to Main Menu"
                )
                sub_choice = Prompt.ask("Choose settings option", choices=["1", "2", "3", "4", "5", "6", "7", "8", "9", "10"])

                if sub_choice == "1":
                    path = Prompt.ask("Enter Excel file path", default=config.dataset.excel_file_name)
                    config.dataset.excel_file_name = path
                    toml_processor.save(config, config_path)
                    logger.info(f"Updated Excel file path to {path}")

                elif sub_choice == "2":
                    sheet = Prompt.ask("Enter Excel target sheet", default=config.dataset.excel_target_sheet)
                    config.dataset.excel_target_sheet = sheet
                    toml_processor.save(config, config_path)
                    logger.info(f"Updated Excel target sheet to {sheet}")

                elif sub_choice == "3":
                    sludge = Prompt.ask("Enter sludge image prefix", default=config.dataset.images.sludge_file_name_mapping)
                    lba = Prompt.ask("Enter LBA image prefix", default=config.dataset.images.lba_file_name_mapping)
                    config.dataset.images.sludge_file_name_mapping = sludge
                    config.dataset.images.lba_file_name_mapping = lba
                    toml_processor.save(config, config_path)
                    logger.info(f"Updated image prefixes: Sludge='{sludge}', LBA='{lba}'")

                elif sub_choice == "4":
                    while True:
                        console.print()
                        map_table = Table(title="Mapped Column Renames", show_header=True, header_style="bold magenta")
                        map_table.add_column("Original Excel Column", style="green")
                        map_table.add_column("Mapped English Name", style="cyan")
                        for k, v in config.dataset.rename_mapping.items():
                            map_table.add_row(k, v)
                        console.print(map_table)

                        console.print(
                            "Rename Mappings:\n"
                            "  1. Add Column mapping\n"
                            "  2. Delete Column mapping\n"
                            "  3. Reset to default 25 columns\n"
                            "  4. Back"
                        )
                        map_choice = Prompt.ask("Choose option", choices=["1", "2", "3", "4"])

                        if map_choice == "1":
                            orig = Prompt.ask("Enter original Russian Excel header name")
                            eng = Prompt.ask("Enter target English column name")
                            config.dataset.rename_mapping[orig] = eng
                            toml_processor.save(config, config_path)
                            logger.info(f"Added mapping: '{orig}' -> '{eng}'")

                        elif map_choice == "2":
                            orig = Prompt.ask("Enter original header to delete mapping for")
                            if orig in config.dataset.rename_mapping:
                                del config.dataset.rename_mapping[orig]
                                toml_processor.save(config, config_path)
                                logger.info(f"Deleted mapping for '{orig}'")
                            else:
                                console.print("[red]Mapping not found.[/red]")

                        elif map_choice == "3":
                            reset = Confirm.ask("Are you sure you want to reset all rename mappings to defaults?")
                            if reset:
                                config.dataset.rename_mapping = dict(DEFAULT_RENAME_MAPPING)
                                toml_processor.save(config, config_path)
                                logger.info("Reset rename mappings to defaults")

                        elif map_choice == "4":
                            break

                elif sub_choice == "5":
                    while True:
                        console.print()
                        console.print(
                            "[bold yellow]Augmentation Settings Menu:[/bold yellow]\n"
                            f"  1. Toggle Augmentation (current: {config.dataset.augmentation.enabled})\n"
                            f"  2. Edit Augmentation Ratio (current: {config.dataset.augmentation.ratio})\n"
                            f"  3. Toggle Rotate (current: {config.dataset.augmentation.enable_rotate})\n"
                            f"  4. Toggle Crop (current: {config.dataset.augmentation.enable_crop})\n"
                            "  5. Back"
                        )
                        aug_choice = Prompt.ask("Choose option", choices=["1", "2", "3", "4", "5"])

                        if aug_choice == "1":
                            config.dataset.augmentation.enabled = not config.dataset.augmentation.enabled
                            toml_processor.save(config, config_path)
                            logger.info(f"Augmentation status set to {config.dataset.augmentation.enabled}")

                        elif aug_choice == "2":
                            ratio = int(Prompt.ask("Enter ratio (augmented images per real)", default=str(config.dataset.augmentation.ratio)))
                            config.dataset.augmentation.ratio = ratio
                            toml_processor.save(config, config_path)
                            logger.info(f"Augmentation ratio set to {ratio}")

                        elif aug_choice == "3":
                            config.dataset.augmentation.enable_rotate = not config.dataset.augmentation.enable_rotate
                            toml_processor.save(config, config_path)
                            logger.info(f"Augmentation rotate status set to {config.dataset.augmentation.enable_rotate}")

                        elif aug_choice == "4":
                            config.dataset.augmentation.enable_crop = not config.dataset.augmentation.enable_crop
                            toml_processor.save(config, config_path)
                            logger.info(f"Augmentation crop status set to {config.dataset.augmentation.enable_crop}")

                        elif aug_choice == "5":
                            break

                elif sub_choice == "6":
                    while True:
                        console.print()
                        console.print(
                            "[bold yellow]Image Folders Settings Menu:[/bold yellow]\n"
                            f"  1. Sludge Folder (current: {config.dataset.images.images_sludge_folder})\n"
                            f"  2. LBA Folder (current: {config.dataset.images.images_lba_folder})\n"
                            f"  3. Sludge Augmented Folder (current: {config.dataset.images.images_sludge_augmented_folder})\n"
                            f"  4. LBA Augmented Folder (current: {config.dataset.images.images_lba_augmented_folder})\n"
                            "  5. Back"
                        )
                        f_choice = Prompt.ask("Choose option", choices=["1", "2", "3", "4", "5"])
                        if f_choice == "1":
                            folder = Prompt.ask("Enter sludge folder name", default=config.dataset.images.images_sludge_folder)
                            config.dataset.images.images_sludge_folder = folder
                            toml_processor.save(config, config_path)
                            logger.info(f"Updated sludge folder to {folder}")
                        elif f_choice == "2":
                            folder = Prompt.ask("Enter LBA folder name", default=config.dataset.images.images_lba_folder)
                            config.dataset.images.images_lba_folder = folder
                            toml_processor.save(config, config_path)
                            logger.info(f"Updated LBA folder to {folder}")
                        elif f_choice == "3":
                            folder = Prompt.ask("Enter sludge augmented folder name", default=config.dataset.images.images_sludge_augmented_folder)
                            config.dataset.images.images_sludge_augmented_folder = folder
                            toml_processor.save(config, config_path)
                            logger.info(f"Updated sludge augmented folder to {folder}")
                        elif f_choice == "4":
                            folder = Prompt.ask("Enter LBA augmented folder name", default=config.dataset.images.images_lba_augmented_folder)
                            config.dataset.images.images_lba_augmented_folder = folder
                            toml_processor.save(config, config_path)
                            logger.info(f"Updated LBA augmented folder to {folder}")
                        elif f_choice == "5":
                            break

                elif sub_choice == "7":
                    config.dataset.replace_nan = not config.dataset.replace_nan
                    toml_processor.save(config, config_path)
                    logger.info(f"Replace NaN status set to {config.dataset.replace_nan}")

                elif sub_choice == "8":
                    algo = Prompt.ask(
                        "Enter compression algorithm (DEFLATE / LZMA / ZSTD)",
                        choices=["DEFLATE", "LZMA", "ZSTD"],
                        default=config.dataset.compression_algorithm.upper()
                    ).upper()
                    config.dataset.compression_algorithm = algo
                    
                    if algo in ("DEFLATE", "ZSTD"):
                        default_level = 3 if algo == "ZSTD" else 6
                        level = int(Prompt.ask(
                            f"Enter compression level ({'1-22' if algo == 'ZSTD' else '0-9'})",
                            default=str(config.dataset.compression_level if config.dataset.compression_algorithm == algo else default_level)
                        ))
                        # validate and clamp
                        if algo == "ZSTD":
                            level = max(1, min(22, level))
                        else:
                            level = max(0, min(9, level))
                        config.dataset.compression_level = level
                        logger.info(f"Updated compression settings: Algorithm='{algo}', Level={level}")
                    else:
                        # LZMA
                        logger.info(f"Updated compression settings: Algorithm='{algo}'")
                    
                    toml_processor.save(config, config_path)

                elif sub_choice == "9":
                    folder = Prompt.ask("Enter input folder", default=config.dataset.input_folder)
                    resolved_folder = resolve_input_folder(folder)
                    if resolved_folder != folder.strip():
                        console.print(
                            f"[yellow]Input folder is invalid. Using default: '{DEFAULT_INPUT_FOLDER}'.[/yellow]"
                        )
                    config.dataset.input_folder = resolved_folder
                    toml_processor.save(config, config_path)
                    logger.info(f"Updated input folder to {resolved_folder}")

                elif sub_choice == "10":
                    break

        elif choice == "4":
            # Save to artifacts
            subfolder_run = Prompt.ask("Enter subfolder to pack artifacts from (leave empty for root)", default="")
            target_output_dir = os.path.join("output", subfolder_run) if subfolder_run else "output"
            
            algo = Prompt.ask(
                "Choose compression algorithm (DEFLATE / LZMA / ZSTD)",
                choices=["DEFLATE", "LZMA", "ZSTD"],
                default=config.dataset.compression_algorithm.upper()
            ).upper()
            
            level = None
            if algo in ("DEFLATE", "ZSTD"):
                default_level = 3 if algo == "ZSTD" else 6
                level = int(Prompt.ask(
                    f"Choose compression level ({'1-22' if algo == 'ZSTD' else '0-9'})",
                    default=str(config.dataset.compression_level if config.dataset.compression_algorithm == algo else default_level)
                ))
            
            try:
                zip_path = pack_use_case.execute(
                    output_dir=target_output_dir,
                    artifacts_dir=artifacts_dir,
                    compression_algorithm=algo,
                    compression_level=level
                )
                console.print(f"[bold green]ZIP Archive created successfully at: {zip_path}[/bold green]")
            except Exception as e:
                logger.error(f"Failed to pack artifacts: {e}")

        elif choice == "5":
            logger.info("Closing application")
            console.print("[cyan]Application closed. Goodbye![/cyan]")
            sys.exit(0)


@app.command(help="Generate dataset from configured input Excel file.")
def generate(
    config_path: str = typer.Option("config.toml", "--config", "-c", help="Path to config TOML file"),
    excel_path: Optional[str] = typer.Option(None, "--excel-path", "-e", help="Override config Excel input file path"),
    sheet_name: Optional[str] = typer.Option(None, "--sheet-name", "-s", help="Override config Excel target sheet name"),
    clear_output_before_execution: bool = typer.Option(
        False, "--clear-output-before-execution", help="Clear output directory if not empty"
    ),
    augment: Optional[bool] = typer.Option(None, "--augment/--no-augment", help="Enable/disable image augmentation"),
    augment_ratio: Optional[int] = typer.Option(None, "--augment-ratio", help="Override augmentation ratio"),
    enable_rotate: Optional[bool] = typer.Option(None, "--enable-rotate/--disable-rotate", help="Toggle rotation augmentation"),
    enable_crop: Optional[bool] = typer.Option(None, "--enable-crop/--disable-crop", help="Toggle crop augmentation"),
    subfolder: Optional[str] = typer.Option(None, "--subfolder", "-f", help="Subfolder name for input/output data"),
    replace_nan: Optional[bool] = typer.Option(None, "--replace-nan/--no-replace-nan", help="Replace empty/not-available (e.g. '-') values with NaN")
):
    """Generate command line subcommand (non-interactive)."""
    logger = RichLogger(console)
    logger.info("Running command: generate")

    toml_processor, generate_use_case, _, _ = get_services(logger)

    config = toml_processor.load(config_path)
    ensure_default_mapping(config, toml_processor, config_path)

    # CLI Overrides
    target_sheet = sheet_name if sheet_name is not None else config.dataset.excel_target_sheet
    subfolder_name = subfolder if subfolder is not None else ""

    # Resolve Excel file path
    if excel_path is not None:
        resolved_excel_path = excel_path
    else:
        excel_filename = os.path.basename(config.dataset.excel_file_name)
        input_folder = resolve_input_folder(config.dataset.input_folder)
        if input_folder != config.dataset.input_folder:
            logger.warning(
                f"Input folder '{config.dataset.input_folder}' is invalid; using '{input_folder}'"
            )
        if subfolder_name:
            resolved_excel_path = os.path.join(input_folder, subfolder_name, excel_filename)
        else:
            resolved_excel_path = os.path.join(input_folder, excel_filename)

    if augment is not None:
        config.dataset.augmentation.enabled = augment
    if augment_ratio is not None:
        config.dataset.augmentation.ratio = augment_ratio
    if enable_rotate is not None:
        config.dataset.augmentation.enable_rotate = enable_rotate
    if enable_crop is not None:
        config.dataset.augmentation.enable_crop = enable_crop

    if not resolved_excel_path:
        logger.error("No input Excel file specified in config or parameters")
        raise typer.BadParameter("Missing input Excel file.")

    if not os.path.exists(resolved_excel_path):
        logger.error(f"Excel file not found at: {resolved_excel_path}")
        raise FileNotFoundError(f"Excel file not found at: {resolved_excel_path}")

    output_dir_to_check = os.path.join("output", subfolder_name) if subfolder_name else "output"
    if not check_directory_empty(output_dir_to_check):
        if clear_output_before_execution:
            clear_directory(output_dir_to_check)
            logger.info(f"Cleared output directory '{output_dir_to_check}' before generation")
        else:
            logger.error(f"Output directory '{output_dir_to_check}' is not empty and --clear-output-before-execution was not provided")
            raise ValueError(
                f"Output directory '{output_dir_to_check}' contains files. Either empty it manually or pass the "
                "--clear-output-before-execution option."
            )

    try:
        ignored = generate_use_case.execute(
            excel_path=resolved_excel_path,
            sheet_name=target_sheet,
            config=config,
            output_dir="output",
            subfolder=subfolder_name,
            replace_nan=replace_nan
        )

        # Output ignored columns to terminal
        if ignored:
            console.print("\n[bold yellow]Ignored Columns Summary:[/bold yellow]")
            for col in ignored:
                console.print(f"  - {col}")
        else:
            console.print("\n[bold green]All columns from Excel mapped and processed successfully.[/bold green]")

    except Exception as e:
        logger.error(f"Generation failed: {e}")
        sys.exit(1)


@app.command(help="Merge separate datasets into a single master metadata file.")
def merge(
    inputs: Optional[str] = typer.Option(None, "--inputs", "-i", help="Comma-separated file paths to merge"),
    include_subfolder: Optional[List[str]] = typer.Option(None, "--include-subfolder", help="Subfolder(s) to merge (can be specified multiple times)"),
    output_dir: Optional[str] = typer.Option(None, "--output-dir", "-d", help="Directory to save merged files"),
    base_name: str = typer.Option("merged_metadata", "--base-name", "-n", help="Base name of output files"),
    drop_duplicates: bool = typer.Option(True, "--drop-duplicates/--no-drop-duplicates", help="Drop duplicate records based on well_id, interval_start, and interval_end"),
    copy_images: bool = typer.Option(True, "--copy-images/--no-copy-images", help="Copy referenced images to the merged folder")
):
    """Merge command line subcommand (non-interactive)."""
    logger = RichLogger(console)
    logger.info("Running command: merge")

    if not inputs and not include_subfolder:
        logger.error("You must specify either --inputs or --include-subfolder.")
        raise typer.BadParameter("You must specify either --inputs or --include-subfolder.")

    _, _, merge_use_case, _ = get_services(logger)

    target_output_dir = output_dir if output_dir is not None else "output"

    file_paths = []
    if inputs:
        file_paths = [path.strip() for path in inputs.split(",") if path.strip()]
    
    if include_subfolder:
        for sub in include_subfolder:
            sub_path = os.path.join("output", sub)
            if not os.path.exists(sub_path):
                logger.warning(f"Subfolder directory '{sub_path}' does not exist. Skipping.")
                continue
            for root, _, filenames in os.walk(sub_path):
                for f in filenames:
                    if f.endswith((".csv", ".parquet")):
                        file_paths.append(os.path.join(root, f).replace("\\", "/"))

    if not file_paths:
        logger.error("No valid inputs or files found for merge")
        raise typer.BadParameter("No valid files found to merge.")

    try:
        merge_use_case.execute(file_paths, target_output_dir, base_name, drop_duplicates=drop_duplicates, copy_images=copy_images)
    except Exception as e:
        logger.error(f"Merge failed: {e}")
        sys.exit(1)


@app.command(help="Package all generated files into a ZIP archive inside artifacts/.")
def pack(
    output_dir: Optional[str] = typer.Option(None, "--output-dir", help="Source folder to package"),
    artifacts_dir: str = typer.Option("artifacts", "--artifacts-dir", help="Destination folder for archive"),
    subfolder: Optional[str] = typer.Option(None, "--subfolder", "-f", help="Subfolder to package"),
    compression_algorithm: Optional[str] = typer.Option(
        None, "--compression-algorithm", "--compression", help="Compression algorithm to use (DEFLATE, LZMA, ZSTD)"
    ),
    compression_level: Optional[int] = typer.Option(
        None, "--compression-level", help="Compression level (0-9 for DEFLATE, 1-22 for ZSTD)"
    )
):
    """Pack command line subcommand (non-interactive)."""
    logger = RichLogger(console)
    logger.info("Running command: pack")

    # Load config to get default settings
    config_path = "config.toml"
    toml_processor, _, _, pack_use_case = get_services(logger)
    config = toml_processor.load(config_path)

    target_output_dir = output_dir if output_dir is not None else (os.path.join("output", subfolder) if subfolder else "output")

    algo = compression_algorithm if compression_algorithm is not None else config.dataset.compression_algorithm
    level = compression_level if compression_level is not None else config.dataset.compression_level

    try:
        zip_path = pack_use_case.execute(
            output_dir=target_output_dir,
            artifacts_dir=artifacts_dir,
            compression_algorithm=algo,
            compression_level=level
        )
        console.print(f"[bold green]ZIP archive packaged at: {zip_path}[/bold green]")
    except Exception as e:
        logger.error(f"Packing failed: {e}")
        sys.exit(1)
