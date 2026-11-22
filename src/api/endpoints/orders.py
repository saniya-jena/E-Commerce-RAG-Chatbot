import secrets
from fastapi import APIRouter, HTTPException, Query, Header, Depends, Request
from pydantic import BaseModel, Field
from typing import List, Dict, Any
import pandas as pd
from ...config import Settings

router = APIRouter()
settings = Settings()
ORDER_RESPONSE_FIELDS = ['Order_ID', 'Customer_Id', 'Product', 'Order_Date', 'Sales', 'Shipping_Cost', 'Order_Priority']

def order_records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    """Return the stable order API schema used by the dashboard."""
    result = frame.reindex(columns=ORDER_RESPONSE_FIELDS).where(pd.notna(frame), None).copy()
    result['Order_Date'] = pd.to_datetime(result['Order_Date'], errors='coerce').dt.strftime('%Y-%m-%d')
    result['Order_Date'] = result['Order_Date'].where(result['Order_Date'].notna(), None)
    return result.to_dict('records')

class CustomerLogin(BaseModel):
    customer_id: int = Field(gt=0)

def authorize_order_access(access_token: str | None = Header(default=None, alias='X-Order-Access-Token')):
    """Customer ID alone is not sufficient to access private order information."""
    if not settings.ORDER_ACCESS_TOKEN or not access_token or not secrets.compare_digest(access_token, settings.ORDER_ACCESS_TOKEN):
        raise HTTPException(status_code=401, detail='A valid order access token is required.')

def authenticated_customer_id(request: Request) -> int:
    """Identity is established by the application's authenticated session."""
    if 'session' not in request.scope:
        raise HTTPException(status_code=401, detail='Order access is not configured.')
    if not request.session.get('authenticated') or not isinstance(request.session.get('customer_id'), int):
        raise HTTPException(status_code=401, detail='Sign in to view your orders.')
    return request.session['customer_id']

@router.post('/session/login')
async def login_customer(payload: CustomerLogin, request: Request):
    if 'session' not in request.scope:
        raise HTTPException(status_code=503, detail='Session authentication is not configured.')
    if ORDER_DF is None or not (ORDER_DF['Customer_Id'] == payload.customer_id).any():
        raise HTTPException(status_code=401, detail='Customer ID was not found.')
    request.session.update({'authenticated': True, 'customer_id': payload.customer_id})
    return {'customer_id': payload.customer_id}

@router.get('/session')
async def current_customer(customer_id: int = Depends(authenticated_customer_id)):
    return {'customer_id': customer_id}

@router.post('/session/logout')
async def logout_customer(request: Request):
    if 'session' in request.scope:
        request.session.clear()
    return {'ok': True}

# Load order data
try:
    ORDER_DF = pd.read_csv(settings.ORDER_DATA_PATH)
    if 'Order_ID' not in ORDER_DF.columns:
        ORDER_DF['Order_ID'] = range(1, len(ORDER_DF) + 1)
    if 'Order_Date' not in ORDER_DF.columns and 'Order_DateTime' in ORDER_DF.columns:
        ORDER_DF['Order_Date'] = ORDER_DF['Order_DateTime']
    ORDER_DF['Order_Date'] = pd.to_datetime(ORDER_DF['Order_Date'], errors='coerce')
    # Keep numeric/date nulls null. Only textual fields use an empty value.
    text_columns = ORDER_DF.select_dtypes(include=['object', 'string']).columns
    ORDER_DF[text_columns] = ORDER_DF[text_columns].fillna('')
    print(f"Successfully loaded orders data from {settings.ORDER_DATA_PATH}")
except Exception as e:
    print(f"Error loading orders data: {str(e)}")
    ORDER_DF = None

@router.get("/customer/{customer_id}", response_model=List[Dict[str, Any]])
async def get_customer_orders(
    customer_id: int,
    limit: int = Query(default=10, ge=1, le=100),
    _: None = Depends(authorize_order_access)
):
    """Retrieve orders for a specific customer"""
    if ORDER_DF is None:
        raise HTTPException(status_code=500, detail="Order data not loaded")
    
    customer_orders = ORDER_DF[ORDER_DF['Customer_Id'] == customer_id].copy()
    
    if customer_orders.empty:
        raise HTTPException(
            status_code=404, 
            detail=f"No orders found for customer {customer_id}"
        )
    
    # Sort by date descending and limit results
    if 'Order_DateTime' in customer_orders.columns:
        customer_orders = customer_orders.sort_values('Order_DateTime', ascending=False)
    elif 'Order_Date' in customer_orders.columns:
        customer_orders = customer_orders.sort_values('Order_Date', ascending=False)
    
    customer_orders = customer_orders.head(limit)
    
    return order_records(customer_orders)

@router.get("/priority/{priority}", response_model=List[Dict[str, Any]])
async def get_orders_by_priority(
    priority: str,
    limit: int = Query(default=10, ge=1, le=100),
    _: None = Depends(authorize_order_access)
):
    """Retrieve orders with specific priority level"""
    if ORDER_DF is None:
        raise HTTPException(status_code=500, detail="Order data not loaded")
    
    priority_orders = ORDER_DF[
        ORDER_DF['Order_Priority'].str.lower() == priority.lower()
    ].copy()
    
    if priority_orders.empty:
        raise HTTPException(
            status_code=404,
            detail=f"No orders found with priority '{priority}'"
        )
    
    # Sort by date descending and limit results
    if 'Order_DateTime' in priority_orders.columns:
        priority_orders = priority_orders.sort_values('Order_DateTime', ascending=False)
    elif 'Order_Date' in priority_orders.columns:
        priority_orders = priority_orders.sort_values('Order_Date', ascending=False)
    
    priority_orders = priority_orders.head(limit)
    
    return order_records(priority_orders)

@router.get('/me', response_model=List[Dict[str, Any]])
async def get_my_orders(customer_id: int = Depends(authenticated_customer_id), limit: int = Query(default=10, ge=1, le=100)):
    return await get_customer_orders(customer_id, limit, None)

@router.get('/me/priority', response_model=List[Dict[str, Any]])
async def get_my_high_priority_orders(customer_id: int = Depends(authenticated_customer_id), limit: int = Query(default=10, ge=1, le=100)):
    if ORDER_DF is None:
        raise HTTPException(status_code=500, detail='Order data not loaded')
    result = ORDER_DF[(ORDER_DF['Customer_Id'] == customer_id) & (ORDER_DF['Order_Priority'].str.casefold() == 'high')].copy().head(limit)
    return order_records(result)
