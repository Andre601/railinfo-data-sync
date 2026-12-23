# Railinfo Data Sync

This repository contains a GitHub Action used to update JSON data on the [Mr. Julsens server Wiki](https://julsenmcserver.miraheze.org/wiki/Main_Page).

It does so by fetching the data from the [Railinfo Site's API](https://railinfo.juliandev02.me/api_docs), namely the Lines API Endpoint, and uploads it to the [`Template:RailInfo/data`](https://julsenmcserver.miraheze.org/wiki/Template:RailInfo/data) page on the wiki using a Bot Account.

## Why?

The Wiki provides a Module to display Lines from the Railinfo site, using the API's JSON.  
This requires an external web request to be performed. Unfortunately did Miraheze, the Wiki host, remove the extension allowing such external connections, due to security concerns.

This aproach acts as a workaround, allowing the Modrule to use up-to-date data without the need of manually updating it ourself.

## Statistics

Here are some statistics fetched from the last Workflow run: `23. December 2026 01:07:53 UTC`

### All Lines

| Total | Running | Possible Delays | Partially Suspended | Suspended | No Scheduled Service |
|------:|--------:|----------------:|--------------------:|----------:|---------------------:|
|   180 |     122 |               3 |                   6 |        14 |                   35 |

### Train Lines

| Total | Running | Possible Delays | Partially Suspended | Suspended | No Scheduled Service |
|------:|--------:|----------------:|--------------------:|----------:|---------------------:|
|   139 |     102 |               3 |                   3 |        10 |                   21 |

### Metro Lines

| Total | Running | Possible Delays | Partially Suspended | Suspended | No Scheduled Service |
|------:|--------:|----------------:|--------------------:|----------:|---------------------:|
|    16 |       3 |               0 |                   3 |         0 |                   10 |

### Tram Lines

| Total | Running | Possible Delays | Partially Suspended | Suspended | No Scheduled Service |
|------:|--------:|----------------:|--------------------:|----------:|---------------------:|
|    14 |       8 |               0 |                   0 |         4 |                    2 |

### Bus Lines

| Total | Running | Possible Delays | Partially Suspended | Suspended | No Scheduled Service |
|------:|--------:|----------------:|--------------------:|----------:|---------------------:|
|     9 |       9 |               0 |                   0 |         0 |                    0 |

### Private Lines

| Total | Running | Possible Delays | Partially Suspended | Suspended | No Scheduled Service |
|------:|--------:|----------------:|--------------------:|----------:|---------------------:|
|     2 |       0 |               0 |                   0 |         0 |                    2 |

### Chart

```mermaid
xychart
    title "Lines"
    x-axis ["Running", "Possible Delays", "Partially Suspended", "Suspended", "No Scheduled Service"]
    y-axis "Number of Lines"
bar "Train Lines" [102, 3, 3, 10, 21]
bar "Metro Lines" [3, 0, 3, 0, 10]
bar "Tram Lines" [8, 0, 0, 4, 2]
bar "Bus Lines" [9, 0, 0, 0, 0]
bar "Private Lines" [0, 0, 0, 0, 2]
```
