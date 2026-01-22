import requests
from bs4 import BeautifulSoup
import json
from pathlib import Path

url = 'https://www.irs.gov/views/ajax'

params = {
    "_wrapper_format": "drupal_ajax",
    "view_name": "pup_picklists",
    "view_display_id": "prior_year_products",
    "view_args": "",
    "view_path": "/node/108776",
    "view_base_path": "",
    "pager_element": "0",
    "_drupal_ajax": "1"
}

headers = {
    "User-Agent": "Mozilla/5.0",
    "X-Requested-With": "XMLHttpRequest",
    "Accept": "application/json, text/javascript, */*; q=0.01"
}

# function to extract <tr> tags from the table body of the HTML
def extract_table_rows(html):
    soup = BeautifulSoup(html, 'lxml')
    return soup.select('table.pup-table tbody tr')

# a dictionary of all form names as keys with its associated info (title, revision date, pdf link) as values
all_table_rows = {}

# Scrapes all IRS prior-year form data and populates the all_table_rows dictionary
def scrape_all_forms():
    page = 0

    while True:
        params['page'] = str(page)
        response = requests.get(url, params=params, headers=headers)
        response.raise_for_status()
        data = response.json()

        # end while loop if response is empty 
        if not data:
            break

        # retrieve HTML from response
        html = ''
        for data_dict in data:
            if data_dict.get('command', '') == 'insert' and data_dict.get('method', '') == 'replaceWith':
                html = data_dict.get('data', '')
                break
        
        # end while loop if no HTML is found
        if not html:
            break

        table_rows = extract_table_rows(html)

        # end while loop if no <tr> tags are found
        if not table_rows:
            break

        for row in table_rows:
            cols = row.find_all('td')
            if len(cols) < 3: # avoiding IndexError in case of messed up data row
                continue

            product_number = cols[0].text.strip()
            title = cols[1].text.strip()
            revision_date = cols[2].text.strip()

            base_url = "https://www.irs.gov"
            a_tag = cols[0].find('a')
            pdf_link = base_url + a_tag.get('href') if a_tag else None # controls for if PDF link doesn't exist

            if product_number in all_table_rows:
                revision_date_dict = all_table_rows[product_number][1]
                revision_date_dict[revision_date] = pdf_link
            else:
                all_table_rows[product_number] = [title, {revision_date: pdf_link}]

        page += 1


def return_tax_form_info(tax_form_list):
    final_form_list = []
    invalid_form_names = []

    unique_tax_form_list = list(dict.fromkeys(tax_form_list)) # if user inputs same Product Number twice, it only returns results for it once

    for tax_form in unique_tax_form_list:
        if tax_form not in all_table_rows:
            invalid_form_names.append(tax_form)
            continue

        form_title = all_table_rows[tax_form][0]
        min_year, max_year = min(all_table_rows[tax_form][1]), max(all_table_rows[tax_form][1])

        final_form_list.append({"form_number": tax_form, "form_title": form_title, "min_year": int(min_year), "max_year": int(max_year)})
    
    if final_form_list:
        print(json.dumps(final_form_list, indent = 4))
        print('')

    if invalid_form_names and final_form_list:
        print(f"Invalid Product Numbers not included in the results: {invalid_form_names}\n")
    elif invalid_form_names and not final_form_list:
        print('None of the Product Number(s) you entered were valid')
        print(f'Entries: {invalid_form_names}\n')


def download_tax_form_pdf(tax_form_name, year_range):
    if tax_form_name not in all_table_rows:
        print(f"There are no Product Numbers matching the name '{tax_form_name}' \n")
        return None
    
    if '-' not in year_range:
        print('Year range must be in the format YYYY-YYYY \n')
        return None

    year_range_list = year_range.split('-')
    year_range_list[0], year_range_list[1] = year_range_list[0].strip(), year_range_list[1].strip() # controlling for if there are spaces between the dash and numbers in the year range
    
    # controlling for if year in year range isn't 4 numbers long or contains non-numeric characters
    if len(year_range_list[0]) != 4 or not year_range_list[0].isdigit():
        print(f"{year_range_list[0]} is not a valid year, please try again \n")
        return None
    elif len(year_range_list[1]) != 4 or not year_range_list[1].isdigit():
        print(f"{year_range_list[1]} is not a valid year, please try again")
        print('')
        return None

    lower_year, upper_year = int(min(year_range_list)), int(max(year_range_list))

    # sorting dictionary of revision dates so downloads can be in numerical order
    sorted_form_years_dict = dict(sorted(all_table_rows[tax_form_name][1].items()))

    # list of years in range for the selected tax form
    matching_form_years = [year for year in sorted_form_years_dict if lower_year <= int(year) <= upper_year]

    if not matching_form_years:
        print(f"There are no Product Numbers in that date range for {tax_form_name} \n")
        return None

    base_folder = Path(__file__).parent # retrieving the name of the folder that main.py lives in
    form_folder = base_folder / "form_downloads" / tax_form_name
    form_folder.mkdir(parents=True, exist_ok=True)
    
    successful_pdf_downloads = 0 # tracking all successful downloads
    missing_pdf_years = [] # tracking years for which PDF is missing in case a form doesn't have an associated PDF

    for year in matching_form_years:
        pdf_url = sorted_form_years_dict[year]
        if not pdf_url:
            missing_pdf_years.append(year)
            continue

        pdf_response = requests.get(pdf_url)
        pdf_response.raise_for_status()
        file_path = form_folder / f"{tax_form_name} - {year}.pdf"
        with open(file_path, "wb") as f:
            f.write(pdf_response.content)
        successful_pdf_downloads += 1
    
    if successful_pdf_downloads:
        print(f"{successful_pdf_downloads} PDF files have been saved to the {tax_form_name} folder under form_downloads \n")
    
    if missing_pdf_years:
        print(f'No PDFs were found for these year(s): {missing_pdf_years} \n')


def help_info():
    print(
        """
Available Commands
------------------

info

  Get information about one or more IRS tax forms.

  Example Input:
    Form W-2, Form 1095-C


pdf

  Download PDFs for a tax form within a given year range.

  Example Input:
    Form W-2, 2018-2020


exit

  Exit the program.


Notes
-----
- Product Numbers are case sensitive and need to match the title on the IRS website exactly (e.g. 'Form W-2').
- PDFs are saved under the 'form_downloads/' directory.
"""
    )

def run_cli():
    print('')
    print('IRS data is currently downloading, please hold...')
    scrape_all_forms()
    print(f'Downloading complete. \n')
    print("=" * 48)
    print("Find the Forms! Submission - Felix Laniyan")
    print("=" * 48)
    print('')
    print("Enter 'help' for info about commands.")
    print('')

    while True:
        user_choice = input("Enter command ('info', 'pdf', 'help', or 'exit'): ")

        if user_choice.lower() == 'exit':
            print('Bye! 👋')
            break
        elif user_choice.lower() == 'info':
            forms_input = input("Enter Product Numbers separated by commas (e.g. Form W-2, Form 1095-C): ")
            print('')

            forms_list = forms_input.split(',')
            stripped_list = [form.strip() for form in forms_list]

            return_tax_form_info(stripped_list)
            continue
        elif user_choice.lower() == 'pdf':
            form_info = input("Enter Product Number and year range (e.g. Form W-2, 2018-2020): ")
            print('')

            info_list = form_info.split(',')
            stripped_info = [info.strip() for info in info_list]
            
            if len(stripped_info) != 2:
                print("Invalid input format. The correct format is: Product Number, YYYY-YYYY")
                print('')
                continue

            download_tax_form_pdf(stripped_info[0], stripped_info[1])
            continue
        elif user_choice.lower() == 'help':
            help_info()
            continue
        

if __name__ == "__main__":
    run_cli()
        