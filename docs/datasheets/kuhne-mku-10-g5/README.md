# Kuhne MKU 10 G5 source documents

Manufacturer documents are **not redistributed** in this repository; they are
Kuhne electronic GmbH copyright. Run the fetch command below to download them
locally (the files are git-ignored). Retrieved 2026-12-05.

| Local file | Source |
|---|---|
| `mku-10-g5-description-v1.3.pdf` | [MKU 10 G5 manual V1.3, 02.05.2023](https://shop.kuhne-electronic.com/module/mysydeshop/webforms/download_file.php?file=2432) |
| `mku-pa-3cm-2w-c-manual.pdf` | [MKU PA 3CM-2W C manual V1.0, 02.08.2023](https://shop.kuhne-electronic.com/module/mysydeshop/webforms/download_file.php?file=2646) |
| `app-mku-pa-3cm-2w-a.pdf` | [Application: MKU 10 G5 + PA 3CM-2W A](https://shop.kuhne-electronic.de/userdata/filegallery/original/5_applikation_mku10g5_mkupa3cm2wa_03.12.2019_-_a5.pdf) |
| `app-mku-pa-3cm-4w-a.pdf` | [Application: MKU 10 G5 + PA 3CM-4W A](https://shop.kuhne-electronic.de/userdata/filegallery/original/6_applikation_mku10g5_mkupa3cm4wa_03.12.2019_-_a5.pdf) |
| `app-mku-pa-3cm-8w-a.pdf` | [Application: MKU 10 G5 + PA 3CM-8W A](https://shop.kuhne-electronic.de/userdata/filegallery/original/7_applikation_mku10g5_mkupa3cm8wa_20.11.2019_-_a5.pdf) |
| `block-diagram.png` | [Shop block diagram](https://shop.kuhne-electronic.com/userdata/mysydeshop/images/normal/2431_blockschaltplan_shop.png) |
| `product.png` | [Shop product photo](https://shop.kuhne-electronic.com/userdata/mysydeshop/images/normal/2430_mku-10-g5_shop.png) |

Product pages:
[MKU 10 G5](https://shop.kuhne-electronic.com/kuhne/en/shop/konverter-transverte/transverter/MKU+10+G5+3+cm+Transverter/?card=2018),
[MKU PA 3CM-2W C](https://shop.kuhne-electronic.com/kuhne/en/shop/power-amplifiers/MKU+PA+3CM2W+C+Power+Amplifier/?card=2234),
[MKU PA 3CM-8W A](https://shop.kuhne-electronic.com/kuhne/en/shop/power-amplifiers/MKU+PA+3CM8W+A++GaAsFet+Power+Amplifier/?card=642).

```powershell
# from this directory
$src = @{
  'mku-10-g5-description-v1.3.pdf' = 'https://shop.kuhne-electronic.com/module/mysydeshop/webforms/download_file.php?file=2432'
  'mku-pa-3cm-2w-c-manual.pdf'     = 'https://shop.kuhne-electronic.com/module/mysydeshop/webforms/download_file.php?file=2646'
}
$src.GetEnumerator() | ForEach-Object { Invoke-WebRequest -UseBasicParsing $_.Value -OutFile $_.Key }
```

The engineering evaluation is in
[../../kuhne-mku-10-g5-evaluation.md](../../kuhne-mku-10-g5-evaluation.md).
