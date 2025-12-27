# App Review Sentiment Analysis

A tool to analyze App Store Connect URLs and extract components available for sentiment analysis and review processing.

## Features

- Parse App Store Connect URLs
- Extract app identifiers
- Identify available components for analysis
- Display data points available for each component

## Usage

Run the URL parser:

```bash
python url_parser.py
```

Then enter an App Store Connect URL when prompted. The tool will:
1. Extract the app ID from the URL
2. List all available components for analysis
3. Show what data points are available for each component

## Available Components

- **App Reviews**: User reviews and ratings
- **App Ratings**: Overall rating statistics
- **App Metadata**: Basic app information
- **Version History**: Historical releases and changelogs
- **Review Sentiment**: Sentiment analysis of reviews
- **Competitor Comparison**: Compare with similar apps (requires setup)

## Example URLs

- `https://apps.apple.com/app/id1234567890`
- `https://apps.apple.com/app/my-app-name/id1234567890`

