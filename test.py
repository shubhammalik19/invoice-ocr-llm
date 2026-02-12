#!/usr/bin/env python3
"""
E-way Bill Data Fetcher - Complete script to fetch data from Masters India API
Fetches data from August 1-30, 2025 and handles "No Content" responses properly

USAGE:
    python test.py --fetch    # Fetch all data for August 2025 (default)
    python test.py --test     # Test with single date first  
    python test.py --export   # Export existing results to CSV

CONFIGURATION:
    Modify the API_CONFIG and DATE_CONFIG sections below to change:
    - API credentials and GSTIN
    - Date range
    - Output directory
"""

import requests
import json
import os
import csv
from datetime import datetime, timedelta
import time
import logging
import argparse

# Configuration - Modify these values as needed
API_CONFIG = {
    "base_url": "https://pro.mastersindia.co/getEwayBillData",
    "access_token": "4ba81c79c7246f283424b19777bc50206d4f535a",
    "action": "GetEwayBillsForTransporter",
    "gstin": "19AAYFD5034D1Z8"
}

DATE_CONFIG = {
    "start_year": 2025,
    "start_month": 8,
    "start_day": 1,
    "end_year": 2025,
    "end_month": 8,
    "end_day": 30
}

OUTPUT_CONFIG = {
    "output_directory": "eway_bill_data",
    "log_file": "eway_bill_data_fetch.log"
}

REQUEST_CONFIG = {
    "timeout_seconds": 30,
    "delay_between_requests": 1,
    "max_retries": 3
}

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(OUTPUT_CONFIG["log_file"]),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

class EwayBillDataFetcher:
    def __init__(self):
        self.base_url = API_CONFIG["base_url"]
        self.access_token = API_CONFIG["access_token"]
        self.action = API_CONFIG["action"]
        self.gstin = API_CONFIG["gstin"]
        self.output_dir = OUTPUT_CONFIG["output_directory"]
        
        # Create output directory if it doesn't exist
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Track all responses
        self.all_responses = []
        
    def generate_date_range(self, start_date, end_date):
        """Generate dates from start_date to end_date"""
        current_date = start_date
        while current_date <= end_date:
            yield current_date
            current_date += timedelta(days=1)
    
    def format_date(self, date_obj):
        """Format date to DD/MM/YYYY format required by the API"""
        return date_obj.strftime("%d/%m/%Y")
    
    def build_url(self, date_str):
        """Build the complete URL with parameters"""
        params = {
            'access_token': self.access_token,
            'action': self.action,
            'gstin': self.gstin,
            'generated_date': date_str
        }
        
        # Construct URL with parameters
        url = f"{self.base_url}?"
        url += "&".join([f"{key}={value}" for key, value in params.items()])
        return url
    
    def fetch_data_for_date(self, date_obj):
        """Fetch E-way bill data for a specific date"""
        date_str = self.format_date(date_obj)
        url = self.build_url(date_str)
        
        logger.info(f"Fetching data for date: {date_str}")
        
        try:
            response = requests.get(url, timeout=REQUEST_CONFIG["timeout_seconds"])
            
            # Try to parse JSON response regardless of status code
            try:
                json_data = response.json()
            except json.JSONDecodeError:
                logger.warning(f"Invalid JSON response for date {date_str}")
                json_data = {"error": "Invalid JSON response", "raw_response": response.text}
            
            # Check if this is a "no data" response
            has_data = True
            data_status = "success"
            
            if response.status_code == 204 or (
                isinstance(json_data, dict) and 
                json_data.get("results", {}).get("code") == 204
            ):
                has_data = False
                data_status = "no_data"
                logger.info(f"No data available for date {date_str} - API returned 'No Content'")
            elif response.status_code != 200:
                has_data = False
                data_status = "error"
                logger.warning(f"API error for date {date_str} - Status: {response.status_code}")
            elif isinstance(json_data, dict) and json_data.get("results", {}).get("message"):
                # Check if the message indicates no data
                message = json_data.get("results", {}).get("message", "")
                if "Could not retrieve" in message or "No Content" in str(json_data.get("results", {}).get("status", "")):
                    has_data = False
                    data_status = "no_data"
                    logger.info(f"No data available for date {date_str} - {message}")
            
            # Add metadata
            result = {
                "date": date_str,
                "timestamp": datetime.now().isoformat(),
                "status_code": response.status_code,
                "has_data": has_data,
                "data_status": data_status,
                "url": url,
                "response_data": json_data
            }
            
            # Save individual file
            filename = f"eway_bill_{date_obj.strftime('%Y%m%d')}.json"
            filepath = os.path.join(self.output_dir, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            
            if has_data and data_status == "success":
                logger.info(f"✓ Data retrieved and saved for {date_str}: {filepath}")
            else:
                logger.info(f"○ No data recorded for {date_str} ({data_status}): {filepath}")
            
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed for date {date_str}: {str(e)}")
            error_result = {
                "date": date_str,
                "timestamp": datetime.now().isoformat(),
                "has_data": False,
                "data_status": "request_error",
                "error": str(e),
                "url": url
            }
            return error_result
        
        except Exception as e:
            logger.error(f"Unexpected error for date {date_str}: {str(e)}")
            error_result = {
                "date": date_str,
                "timestamp": datetime.now().isoformat(),
                "has_data": False,
                "data_status": "unexpected_error",
                "error": f"Unexpected error: {str(e)}",
                "url": url
            }
            return error_result
    
    def fetch_all_data(self):
        """Fetch data for all dates from configuration"""
        start_date = datetime(DATE_CONFIG["start_year"], DATE_CONFIG["start_month"], DATE_CONFIG["start_day"])
        end_date = datetime(DATE_CONFIG["end_year"], DATE_CONFIG["end_month"], DATE_CONFIG["end_day"])
        
        logger.info(f"Starting data fetch from {start_date.strftime('%d/%m/%Y')} to {end_date.strftime('%d/%m/%Y')}")
        logger.info(f"API Configuration - GSTIN: {self.gstin}, Action: {self.action}")
        
        for date_obj in self.generate_date_range(start_date, end_date):
            result = self.fetch_data_for_date(date_obj)
            self.all_responses.append(result)
            
            # Add a small delay between requests to be respectful to the API
            time.sleep(REQUEST_CONFIG["delay_between_requests"])
        
        # Save consolidated results
        consolidated_file = os.path.join(self.output_dir, "consolidated_eway_bill_data.json")
        with open(consolidated_file, 'w', encoding='utf-8') as f:
            json.dump(self.all_responses, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Consolidated data saved to: {consolidated_file}")
        
        # Generate summary and separate data files
        self.generate_summary()
        self.separate_data_files()
    
    def separate_data_files(self):
        """Separate responses into files with data and files with no data"""
        responses_with_data = []
        responses_no_data = []
        responses_errors = []
        
        for response in self.all_responses:
            if response.get('has_data', False) and response.get('data_status') == 'success':
                responses_with_data.append(response)
            elif response.get('data_status') == 'no_data':
                responses_no_data.append(response)
            else:
                responses_errors.append(response)
        
        # Save responses with actual data
        if responses_with_data:
            data_file = os.path.join(self.output_dir, "responses_with_data.json")
            with open(data_file, 'w', encoding='utf-8') as f:
                json.dump(responses_with_data, f, indent=2, ensure_ascii=False)
            logger.info(f"Responses with data saved to: {data_file}")
        
        # Save responses with no data
        if responses_no_data:
            no_data_file = os.path.join(self.output_dir, "responses_no_data.json")
            with open(no_data_file, 'w', encoding='utf-8') as f:
                json.dump(responses_no_data, f, indent=2, ensure_ascii=False)
            logger.info(f"Responses with no data saved to: {no_data_file}")
        
        # Save error responses
        if responses_errors:
            error_file = os.path.join(self.output_dir, "responses_errors.json")
            with open(error_file, 'w', encoding='utf-8') as f:
                json.dump(responses_errors, f, indent=2, ensure_ascii=False)
            logger.info(f"Error responses saved to: {error_file}")
    
    def generate_summary(self):
        """Generate a summary of the data fetch operation"""
        total_requests = len(self.all_responses)
        successful_requests = sum(1 for resp in self.all_responses if resp.get('has_data', False) and resp.get('data_status') == 'success')
        no_data_requests = sum(1 for resp in self.all_responses if resp.get('data_status') == 'no_data')
        failed_requests = sum(1 for resp in self.all_responses if resp.get('data_status') not in ['success', 'no_data'])
        
        summary = {
            "total_requests": total_requests,
            "successful_requests_with_data": successful_requests,
            "requests_with_no_data": no_data_requests,
            "failed_requests": failed_requests,
            "success_rate": (successful_requests / total_requests * 100) if total_requests > 0 else 0,
            "no_data_rate": (no_data_requests / total_requests * 100) if total_requests > 0 else 0,
            "date_range": f"{DATE_CONFIG['start_day']:02d}/{DATE_CONFIG['start_month']:02d}/{DATE_CONFIG['start_year']} to {DATE_CONFIG['end_day']:02d}/{DATE_CONFIG['end_month']:02d}/{DATE_CONFIG['end_year']}",
            "generated_at": datetime.now().isoformat(),
            "api_config": {
                "gstin": API_CONFIG["gstin"],
                "action": API_CONFIG["action"]
            }
        }
        
        # Save summary
        summary_file = os.path.join(self.output_dir, "fetch_summary.json")
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Summary: {successful_requests} with data, {no_data_requests} with no data, {failed_requests} failed out of {total_requests} total")
        logger.info(f"Data success rate: {summary['success_rate']:.1f}%, No data rate: {summary['no_data_rate']:.1f}%")
        logger.info(f"Summary saved to: {summary_file}")

def export_results_to_csv(data_dir="eway_bill_data"):
    """Export the fetch results to CSV format for API provider"""
    
    consolidated_file = os.path.join(data_dir, "consolidated_eway_bill_data.json")
    
    if not os.path.exists(consolidated_file):
        print(f"Error: {consolidated_file} not found. Please run the data fetch first.")
        return False
    
    # Load the consolidated data
    with open(consolidated_file, 'r', encoding='utf-8') as f:
        all_responses = json.load(f)
    
    # Prepare CSV data
    csv_data = []
    
    for response in all_responses:
        date = response.get('date', 'Unknown')
        has_data = response.get('has_data', False)
        data_status = response.get('data_status', 'unknown')
        status_code = response.get('status_code', 'N/A')
        
        response_data = response.get('response_data', {})
        
        row = {
            'Date': date,
            'Has_Data': 'Yes' if has_data else 'No',
            'Status': data_status,
            'HTTP_Status_Code': status_code,
            'API_Response_Code': '',
            'API_Message': '',
            'Records_Count': 0,
            'Error_Details': ''
        }
        
        if isinstance(response_data, dict):
            results = response_data.get('results', {})
            
            if 'code' in results:
                row['API_Response_Code'] = results['code']
            if 'message' in results:
                row['API_Message'] = results['message']
            
            if has_data and 'data' in response_data:
                data_section = response_data['data']
                if isinstance(data_section, list):
                    row['Records_Count'] = len(data_section)
                elif isinstance(data_section, dict) and 'records' in data_section:
                    records = data_section['records']
                    if isinstance(records, list):
                        row['Records_Count'] = len(records)
        
        if 'error' in response:
            row['Error_Details'] = response['error']
        
        csv_data.append(row)
    
    # Export to CSV
    csv_filename = os.path.join(data_dir, f"eway_bill_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
    
    fieldnames = [
        'Date', 'Has_Data', 'Status', 'HTTP_Status_Code', 
        'API_Response_Code', 'API_Message', 'Records_Count', 'Error_Details'
    ]
    
    with open(csv_filename, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(csv_data)
    
    # Generate summary
    total_dates = len(csv_data)
    dates_with_data = sum(1 for row in csv_data if row['Has_Data'] == 'Yes')
    dates_no_data = sum(1 for row in csv_data if row['Status'] == 'no_data')
    dates_with_errors = sum(1 for row in csv_data if row['Status'] not in ['success', 'no_data'])
    
    print(f"Results exported to: {csv_filename}")
    print(f"Summary: {dates_with_data} with data, {dates_no_data} with no data, {dates_with_errors} errors out of {total_dates} total")
    
    return True

def test_single_date():
    """Test with a single date to verify the API response handling"""
    print("Testing E-way Bill data fetcher with a single date...")
    
    fetcher = EwayBillDataFetcher()
    test_date = datetime(2025, 8, 1)
    
    print(f"Testing with date: {test_date.strftime('%d/%m/%Y')}")
    print(f"GSTIN: {fetcher.gstin}")
    print("-" * 60)
    
    result = fetcher.fetch_data_for_date(test_date)
    
    print(f"\nResult:")
    print(f"- Date: {result.get('date')}")
    print(f"- Has Data: {result.get('has_data')}")
    print(f"- Status: {result.get('data_status')}")
    print(f"- HTTP Status: {result.get('status_code')}")
    
    response_data = result.get('response_data', {})
    if isinstance(response_data, dict) and 'results' in response_data:
        results = response_data['results']
        print(f"- API Message: {results.get('message', 'N/A')}")
        print(f"- API Code: {results.get('code', 'N/A')}")
    
    print(f"\nTest completed. Check the '{fetcher.output_dir}' directory for the saved file.")
    return result

def main():
    """Main function to run the E-way bill data fetcher"""
    parser = argparse.ArgumentParser(description='E-way Bill Data Fetcher')
    parser.add_argument('--test', action='store_true', help='Test with single date only')
    parser.add_argument('--export', action='store_true', help='Export existing results to CSV')
    parser.add_argument('--fetch', action='store_true', help='Fetch data for all dates')
    
    args = parser.parse_args()
    
    # If no arguments provided, default to fetch
    if not any([args.test, args.export, args.fetch]):
        args.fetch = True
    
    try:
        if args.test:
            print("=" * 60)
            print("TESTING MODE - Single Date Test")
            print("=" * 60)
            test_single_date()
            
        elif args.export:
            print("=" * 60)
            print("EXPORT MODE - Converting Results to CSV")
            print("=" * 60)
            if export_results_to_csv():
                print("Export completed successfully!")
            else:
                print("Export failed. Make sure to run data fetch first.")
                
        elif args.fetch:
            print("=" * 60)
            print("FETCH MODE - Collecting Data for August 2025")
            print("=" * 60)
            fetcher = EwayBillDataFetcher()
            fetcher.fetch_all_data()
            logger.info("Data fetch completed successfully!")
            
            # Auto-export to CSV after successful fetch
            print("\n" + "=" * 60)
            print("AUTO-EXPORT - Creating CSV Report")
            print("=" * 60)
            export_results_to_csv()
            
    except KeyboardInterrupt:
        logger.info("Process interrupted by user")
        
    except Exception as e:
        logger.error(f"An error occurred: {str(e)}")
        raise

if __name__ == "__main__":
    print("E-way Bill Data Fetcher for Masters India API")
    print("Fetches data from August 1-30, 2025")
    print("Properly handles 'No Content' responses as normal")
    print("")
    print("Usage:")
    print("  python test.py --fetch    # Fetch all data (default)")
    print("  python test.py --test     # Test with single date")
    print("  python test.py --export   # Export existing results to CSV")
    print("")
    main()