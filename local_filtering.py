from load_data import load_file
from datetime import date
def filter_by_tag (records, tag = None) -> list: 
    list_tag = []
    if not tag : 
        return records
    clean_tag = tag.strip().lower()
    for record in records : 
        if not record.tags: 
            continue
        else : 
            if clean_tag in [t.strip().lower() for t in record.tags]: 
                list_tag.append(record)
    return list_tag
def filter_by_status (records, status = None) -> list: 
    if not status : 
        return records
    list_status = []
    for record in records : 
        if record.url_status: 
            if record.url_status == status : 
                list_status.append(record)
    return list_status
def filter_by_date(records, date_from = None, date_to = None ): 
    list_records = []
    if not date_from and not date_to : 
        return records
    for record in records :
        if not record.date : 
            continue
        if date_from and date_to : 
             if date_from <= record.date <= date_to:
                 list_records.append(record)
        if date_from and not date_to: 
            if record.date >= date_from:
                list_records.append(record)
        if date_to and not date_from: 
            if record.date <= date_to:
                list_records.append(record)
    return list_records
def filter_by_hostname(records, hostname = None):  
    if not hostname : 
        return records 
    hostname = hostname.strip().lower().lstrip(".")
    dotted = "." + hostname
    list_record = []
    for record in records : 
        if not record.hostname: 
            continue 
        if record.hostname == hostname or record.hostname.endswith(dotted): 
            list_record.append(record)
    return list_record
def filter_records(records, tag=None, status=None, hostname = None, date_from = None, date_to = None):
    result = filter_by_tag(records, tag)
    result = filter_by_status(result, status)
    result = filter_by_hostname(result, hostname)
    result = filter_by_date(result, date_from, date_to)
    return result