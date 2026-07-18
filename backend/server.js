import express from 'express';
import cors from 'cors';
import { v4 as uuidv4 } from 'uuid';
import dotenv from 'dotenv';
dotenv.config();
const app=express();app.use(cors());app.use(express.json());
const PORT=process.env.PORT||3000;
const proxies=[];let proxyIndex=0;
function getNextProxy(){if(proxies.length===0)return null;const p=proxies[proxyIndex%proxies.length];proxyIndex++;return p;}
app.post('/api/launch',(req,res)=>{const {url,count}=req.body;if(!url||!count||count<1)return res.status(400).json({error:"URL and count are required"});const maxInstances=Math.min(parseInt(count),15);const instances=[];for(let i=0;i<maxInstances;i++){const proxy=getNextProxy();instances.push({id:uuidv4(),url,proxyUsed:proxy?"Yes":"No",launchUrl:url});}res.json({success:true,total:instances.length,instances,message:proxies.length>0?`Using rotating proxies (${proxies.length} available)`:"Running without proxies - all instances use server IP"});});
app.get('/',(req,res)=>res.send('Multi Video Launcher Backend is Running ✅'));
app.listen(PORT,()=>console.log(`🚀 Server running on port ${PORT}`));