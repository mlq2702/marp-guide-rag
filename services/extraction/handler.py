import logging
import uuid 
from datetime import datetime, timezone
import extract
from db import save_version, version_exists 

log = logging.getLogger("extraction") 

def build_event(event_type, payload, correlation_id=None):
    """Create an event dictionary in the format from docs/event-schemas.md."""
    event = {
        "eventType": event_type,                              
        "eventId": str(uuid.uuid4()),                 
        "timestamp": datetime.now(timezone.utc).isoformat(), 
        "source": "extraction",                            
        "version": 1,                                        
        "payload": payload,                                  
    }
    if correlation_id: 
        event["correlationId"] = correlation_id 
    return event


def handle_event(event, conn, publish):
    """Process one DocumentDiscovered event.

    Returns "ignored", "unchanged" or "extracted".
    `publish` is a function that sends an event to RabbitMQ (passed in from outside).
    """
    if event.get("eventType") != "DocumentDiscovered":
        return "ignored"

    payload = event["payload"]
    document_id = payload["document_id"]   
    url = payload["url"]
    title = payload.get("title")         
    correlation_id = event.get("correlationId")

    pdf_bytes = extract.download_pdf(url)       
    content_hash = extract.compute_hash(pdf_bytes)  

    # Same PDF as last time (or the same message delivered twice): nothing to do.
    if version_exists(conn, document_id, content_hash):
        log.info("unchanged document_id=%s content_hash=%s", document_id, content_hash[:12])
        return "unchanged"

    pages = extract.extract_pages(pdf_bytes) 
    save_version(conn, document_id, content_hash, title, url, pages)  
    log.info("extracted document_id=%s pages=%d content_hash=%s",
             document_id, len(pages), content_hash[:12])

    publish(build_event(   
        "DocumentExtracted",
        {"document_id": document_id, "content_hash": content_hash, "title": title},
        correlation_id,
    ))
    return "extracted"