export type Product={Product_ID:string;Product_Title:string;Description:string;Category:string;Price:number;Rating:number;Similarity?:number};
export type Order={Order_ID:number;Customer_Id:number;Product:string;Order_Date:string|null;Sales:number;Shipping_Cost:number;Order_Priority:string};
