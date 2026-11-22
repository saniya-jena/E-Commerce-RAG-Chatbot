import axios from 'axios'; import type {Order, Product} from './types';
const api=axios.create({baseURL:import.meta.env.VITE_API_URL||'http://localhost:8000',withCredentials:true});
export const semanticSearch=(data: object)=>api.post<{items:Product[]}>('/products/semantic-search',data).then(r=>r.data.items);
export const myOrders=()=>api.get<Order[]>('/orders/me').then(r=>r.data);
export const myHighPriorityOrders=()=>api.get<Order[]>('/orders/me/priority').then(r=>r.data);
export const login=(customerId:number)=>api.post<{customer_id:number}>('/orders/session/login',{customer_id:customerId}).then(r=>r.data);
export const session=()=>api.get<{customer_id:number}>('/orders/session').then(r=>r.data);
export const logout=()=>api.post('/orders/session/logout');
export const summarize=(query:string,kind:'products'|'orders',items:Product[]|Order[])=>api.post<{summary:string|null}>('/assistant/summary',{query,kind,items}).then(r=>r.data.summary).catch(()=>null);
