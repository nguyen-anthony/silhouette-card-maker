# Plugin System Usage Examples

This document shows how to use the new unified plugin system.

## Using the Plugin Manager

The plugin manager provides a unified interface to all card game plugins:

### List Available Plugins

```bash
python plugins/manager.py list
```

Output:

```
Available plugins:
  altered: ajordat
  digimon: tts, digimoncardio, digimoncarddev, digimoncardapp, digimonmeta, untap
  flesh_and_blood: fabrary
  grand_archive: omnideck
  gundam: deckplanet, limitless
  lorcana: dreamborn
  mtg: mtgo, mtga, archidekt, scryfall_json
  netrunner: text, bbcode, markdown
  one_piece: optcgsim, egman
  riftbound: tts, riftmana
  yugioh: ydke, ydk
```

### Get Plugin Information

```bash
python plugins/manager.py info mtg
```

Output:

```
Plugin: mtg
Supported formats: mtgo, mtga, archidekt, scryfall_json
Parser type: MTGDeckParser
Fetcher type: MTGCardFetcher
```

### Fetch Cards Using Any Plugin

```bash
python plugins/manager.py fetch mtg deck.txt mtgo
python plugins/manager.py fetch yugioh deck.ydk ydk
python plugins/manager.py fetch digimon deck.txt digimoncardio
```

## Using Individual Plugins

You can still use individual plugins directly:

```bash
python plugins/mtg_refactored.py deck.txt mtgo
python plugins/yugioh_refactored.py deck.txt ydk
python plugins/digimon_refactored.py deck.txt digimoncardio
```

## Advanced Usage

### Custom Output Directories

```bash
python plugins/manager.py fetch mtg deck.txt mtgo --front-dir custom/front --double-sided-dir custom/back
```

### Plugin-Specific Options

Some plugins have additional options. Use them directly:

```bash
# Riftbound with image server selection
python plugins/riftbound_refactored.py deck.txt tts --server riftmana

# MTG with printing preferences (when fully implemented)
python plugins/mtg_refactored.py deck.txt mtgo --prefer-older-sets
```

## Supported Deck Formats by Game

### Magic: The Gathering (mtg)

- **simple**: Simple card list format

  ```
  Lightning Bolt
  Counterspell
  Island
  ```

- **mtgo**: MTGO export format

  ```
  1 Lightning Bolt
  4 Island
  ```

- **mtga**: MTG Arena export format

  ```
  1 Lightning Bolt (M21) 162
  4x Island
  ```

- **archidekt**: Archidekt export format

  ```
  1x Lightning Bolt (M21) 162 [Direct Damage]
  ```

- **deckstats**: Deckstats export format

  ```
  1 [M21#162] Lightning Bolt
  2 Counterspell
  ```

- **moxfield**: Moxfield export format

  ```
  1 Lightning Bolt (M21) 162
  2 Counterspell (MH2) 267
  ```

- **scryfall_json**: Scryfall deck builder JSON format

### Yu-Gi-Oh (yugioh)

- **ydk**: Yu-Gi-Oh Deck format

  ```
  #main
  12345678
  87654321
  #extra
  #!side
  ```

- **ydke**: Yu-Gi-Oh Deck Encoded format

  ```
  ydke://AbCdEf!GhIjKl!MnOpQr!
  ```

### Digimon (digimon)

- **tts**: Tabletop Simulator format

  ```
  ["BT1-001", "BT1-002", "BT1-003"]
  ```

- **digimoncardio**: Digimon Card IO format

  ```
  3 Agumon BT1-010
  2 Greymon BT1-014
  ```

- **digimoncardapp**: Digimon Card App format

  ```
  BT1-010 Agumon 3
  BT1-014 Greymon 2
  ```

- **digimonmeta**: Digimon Meta format

  ```
  3 (BT1-010)
  2 (BT1-014)
  ```

- **untap**: Untap format

  ```
  3 Agumon (DCG) (BT1-010)
  2 Greymon [DCG] (BT1-014)
  ```

### Altered (altered)

- **ajordat**: Ajordat format

  ```
  3 QR001
  2 QR002
  ```

### Flesh and Blood (flesh_and_blood)

- **fabrary**: Fabrary format

  ```
  3x Command and Conquer (red)
  2x Enlightened Strike (yellow)
  1x Sink Below (blue)
  ```

### Grand Archive (grand_archive)

- **omnideck**: Omnideck format

  ```
  3 Rai, Storm Seer
  2 Lightning Strike
  ```

### Gundam GCG (gundam)

- **deckplanet**: Deckplanet format

  ```
  3 RX-78-2 Gundam [G-BT01-001]
  2 Beam Rifle [G-BT01-045]
  ```

- **limitless**: Limitless format

  ```
  3 RX-78-2 Gundam G-BT01-001
  2 Beam Rifle G-BT01-045
  ```

### Lorcana (lorcana)

- **dreamborn**: Dreamborn format

  ```
  4 Elsa - Snow Queen
  2 Mickey Mouse - Brave Little Tailor [enchanted]
  ```

### Netrunner (netrunner)

- **text**: Plain text format

  ```
  3x Corroder (Core Set)
  2x Sure Gamble (Core Set) •••
  ```

- **bbcode**: BBCode format

  ```
  3x [url=https://netrunnerdb.com/en/card/1007]Corroder[/url] [i](Core Set)[/i]
  ```

- **markdown**: Markdown format

  ```
  3x [Corroder](https://netrunnerdb.com/en/card/1007) _(Core Set)_
  ```

### One Piece (one_piece)

- **optcgsim**: OPTCG Sim format

  ```
  4xOP01-001
  3xOP01-002
  ```

- **egman**: EG Man format

  ```
  4 OP01-001 Monkey D. Luffy
  3 OP01-002 Roronoa Zoro
  ```

### Riftbound (riftbound)

- **tts**: Tabletop Simulator format

  ```
  RB01-001-1
  RB01-002-2
  ```

- **riftmana**: Riftmana format

  ```
  3 Spirit's Refuge
  2 Mana Crystal
  ```

## Benefits of the New System

### 1\. Unified Interface

- Single command syntax across all games
- Consistent options and behavior
- Easy plugin discovery

### 2\. Automatic Plugin Discovery

- No need to remember plugin names or locations
- Automatic loading of available plugins
- Easy to add new plugins

### 3\. Format Validation

- Automatic validation of supported formats
- Clear error messages for unsupported formats
- Format listing for each plugin

### 4\. Error Handling

- Consistent error reporting across all plugins
- Graceful handling of missing files
- Clear feedback on processing progress

### 5\. Extensibility

- Easy to add new plugins
- Plugin-specific options still available
- Backward compatibility with existing plugins
