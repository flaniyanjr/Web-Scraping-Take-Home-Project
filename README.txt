Python Version: Python 3.8.13

Dependencies
- All required third-party packages are listed in requirements.txt

How to Run the Script
- The script is an interactive command-line tool
- To run the script, run: 
    python main.py

Script Commands
- info (utility 1)
  . Returns information about one or more IRS tax forms
  . Results are printed to the terminal in JSON format
  . Input format:
      Form Name, Form Name, ...
- pdf (utility 2)
  . Downloads PDF files for a tax form within a given year range
  . Input format:
      Form Name, YYYY-YYYY
  . PDF files are saved to the form_downloads folder
- help
  . Displays available commands and usage examples
- exit
  . Exits the program

Coding Decisions
- IRS form data is cached in memory to avoid repeated network requests during interactive use. While the initial data loading takes some time, this approach improves performance for lookups and downloads after the scrape completes
- If the data on the website were updated frequently, a different strategy (such as fetching data on-demand per request or adding a refresh mechanism) could be more appropriate

Additional Notes
- Product Numbers are case sensitive and must match the IRS naming exactly (e.g. "Form W-2")
- IRS data is scraped once when the program starts and reused for all commands during the same session
- Initial data loading may take a while, because all ~24,000 rows of forms are scraped when the script starts
- In the case where Product Numbers don't have an associated PDF link, metadata is still returned and missing PDFs are reported during download
