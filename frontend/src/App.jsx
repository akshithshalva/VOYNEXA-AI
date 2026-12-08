import React, { useEffect, useMemo, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import { Map as MapLibreMap, Marker, ScaleControl, setWorkerUrl } from 'maplibre-gl'
import mapLibreWorkerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url'
import 'maplibre-gl/dist/maplibre-gl.css'
import { Plane, Hotel, Map as MapIcon, Wallet, Bot, Sparkles, ShieldCheck, BrainCircuit, ArrowUpRight, Clock3, CheckCircle2, LoaderCircle, Compass, ChartNoAxesCombined, ExternalLink, MessageCircle, Download, Bookmark, Route, RefreshCw, Send, MapPin, Star, CalendarDays, Users, Search, CircleAlert, Plus, Minus, RotateCcw, X, Building2 } from 'lucide-react'
import Explore from './Explore'

const agents = [
  ['Flight Agent','Duffel flight offers',Plane],['Hotel Agent','Discovery + dated hotel offers',Hotel],['Itinerary Agent','Day-by-day travel design',MapIcon],['Budget Agent','Quotes and planning allowances',Wallet],['Recommendation Agent','Ranks returned choices',Sparkles],['Reviewer Agent','Completeness and provenance',ShieldCheck],
]
const money = (n, currency='INR') => {
  if(n==null)return 'Not returned'
  const code=String(currency||'').toUpperCase()
  if(!/^[A-Z]{3}$/.test(code))return 'Currency unavailable'
  return new Intl.NumberFormat('en-IN',{style:'currency',currency:code,maximumFractionDigits:0}).format(Number(n))
}
const flightPrice = flight => {
  if(!flight)return 'Not returned'
  if(flight.price_in_inr!=null)return money(flight.price_in_inr,'INR')
  return money(flight.price,flight.currency)
}
const flightPriceDetails = flight => {
  if(!flight)return 'No flight offer returned'
  const conversion=flight.fx_conversion
  const travelers=Math.max(Number(flight.passengers)||1,1)
  const total=flight.price_in_inr??flight.price
  const currency=flight.price_in_inr!=null?'INR':flight.currency
  const perTraveler=travelers>1&&total!=null&&Number.isFinite(Number(total))?` · about ${money(Number(total)/travelers,currency)} each`:''
  const fareBasis=`Round-trip total for ${travelers} traveler${travelers===1?'':'s'}${perTraveler}`
  const source=flight.live_mode?'live offer':'sandbox test data—not a real available fare'
  if(conversion?.status==='converted')return `Approx. INR · ${money(flight.price,flight.currency)} original · 1 ${flight.currency} = ₹${Number(conversion.rate).toFixed(4)} (${conversion.rate_date}) · ${fareBasis} · ${source}`
  if(conversion?.status==='native_inr')return `Duffel quote in INR · ${fareBasis} · ${source}`
  if(conversion?.status==='unavailable')return `INR conversion unavailable · ${flight.currency?`${money(flight.price,flight.currency)} original`:'Duffel currency not provided'} · ${fareBasis} · ${source}`
  return flight.currency?`${money(flight.price,flight.currency)} · ${fareBasis} · ${source}`:'Duffel currency not provided'
}
const today = new Date(); today.setDate(today.getDate()+30)
const dateString = d => `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`
const initial = {request:'Plan a 5-day trip from Hyderabad to Goa for 2 people with a ₹30,000 budget',origin:'Hyderabad',destination:'Goa',departure_date:dateString(today),days:5,travelers:2,budget:30000,travel_month:today.getMonth()+1,hotel_rooms:1,adults:2,cabin_class:'economy',interests:['sightseeing','food']}
setWorkerUrl(mapLibreWorkerUrl)

const mapPlaceKey = value => String(value||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim()
const GOA_BOUNDS = [[73.65,14.85],[74.35,15.85]]
const travelDisclaimer = 'Search-only travel planning. Duffel sandbox offers are not live fares. Hotel place discovery does not guarantee room availability; only dated provider offers are priced. Map routes are indicative. Confirm opening hours, fares, hotel terms and route conditions directly with providers. No booking or payment is performed.'

function TripMap({result}) {
  const mapContainer=useRef(null), mapRef=useRef(null), markersRef=useRef([]), fittedTripRef=useRef(null)
  const [mapLoaded,setMapLoaded]=useState(false), [mapError,setMapError]=useState(''), [is3d,setIs3d]=useState(true), [showAttractions,setShowAttractions]=useState(true), [showHotels,setShowHotels]=useState(true), [showRoute,setShowRoute]=useState(true), [selectedPoint,setSelectedPoint]=useState(null)
  const points = useMemo(()=>{
    const attractionPlaces=(result?.attractions||[]).filter(p=>p.latitude!=null&&p.longitude!=null&&p.latitude!==''&&p.longitude!==''&&Number.isFinite(Number(p.latitude))&&Number.isFinite(Number(p.longitude))&&Math.abs(Number(p.latitude))<=90&&Math.abs(Number(p.longitude))<=180)
    const attractionByName=new Map()
    attractionPlaces.forEach(place=>{
      const key=mapPlaceKey(place.name)
      if(key&&!attractionByName.has(key))attractionByName.set(key,place)
    })
    const itineraryStops=new Map()
    ;(result?.itinerary||[]).forEach(day=>(Array.isArray(day.activities)?day.activities:[]).forEach(activity=>{
      const key=mapPlaceKey(activity.place_name||activity.title)
      const place=attractionByName.get(key)
      if(key&&place&&!itineraryStops.has(key))itineraryStops.set(key,{_itineraryStop:itineraryStops.size+1,_itineraryDay:day.day,_latitude:Number(place.latitude),_longitude:Number(place.longitude)})
    }))
    return [
      ...attractionPlaces.map(p=>{
        const stop=itineraryStops.get(mapPlaceKey(p.name))
        const matchesStop=stop&&stop._latitude===Number(p.latitude)&&stop._longitude===Number(p.longitude)
        return {...p,_kind:'attraction',...(matchesStop?{_itineraryStop:stop._itineraryStop,_itineraryDay:stop._itineraryDay}:{})}
      }),
      ...(result?.hotels||[]).map(p=>({...p,_kind:'hotel'}))
    ].filter(p=>p.latitude!=null&&p.longitude!=null&&p.latitude!==''&&p.longitude!==''&&Number.isFinite(Number(p.latitude))&&Number.isFinite(Number(p.longitude))&&Math.abs(Number(p.latitude))<=90&&Math.abs(Number(p.longitude))<=180)
      .map(p=>({...p,latitude:Number(p.latitude),longitude:Number(p.longitude),name:p.name||p.title||'Mapped place'}))
      .filter((p,index,all)=>all.findIndex(other=>other._kind===p._kind&&((p.id&&other.id===p.id)||(other.name===p.name&&other.latitude===p.latitude&&other.longitude===p.longitude)))===index)
      .sort((a,b)=>{
        if(a._kind!==b._kind)return a._kind==='attraction'?-1:1
        return (a._itineraryStop||Number.MAX_SAFE_INTEGER)-(b._itineraryStop||Number.MAX_SAFE_INTEGER)
      })
  },[result?.attractions,result?.hotels,result?.itinerary])
  const visiblePoints=useMemo(()=>points.filter(p=>p._kind==='attraction'?showAttractions:showHotels),[points,showAttractions,showHotels])
  const itineraryPoints=useMemo(()=>visiblePoints.filter(point=>point._itineraryStop),[visiblePoints])
  const mapStopPoints=itineraryPoints.length?itineraryPoints:visiblePoints.filter(point=>point._kind==='attraction').slice(0,5)
  const routeCoordinates=useMemo(()=>(Array.isArray(result?.route?.itinerary_stops)?result.route.geometry||[]:[]).filter(point=>Array.isArray(point)&&point.length>=2&&Number.isFinite(Number(point[0]))&&Number.isFinite(Number(point[1]))).map(([lat,lon])=>[Number(lon),Number(lat)]),[result?.route?.geometry,result?.route?.itinerary_stops])
  const routeData=useMemo(()=>({type:'FeatureCollection',features:routeCoordinates.length>1?[{type:'Feature',properties:{},geometry:{type:'LineString',coordinates:routeCoordinates}}]:[]}),[routeCoordinates])
  const destination=result?.parsed_request?.destination||'Your destination'
  const destinationArea=result?.attraction_provider?.destination_area
  const isGoa=['goa','goa india'].includes(mapPlaceKey(destination))
  const areaBounds=destinationArea?.bounds
  const boundsAreValid=Array.isArray(areaBounds)&&areaBounds.length===2&&areaBounds.every(point=>Array.isArray(point)&&point.length===2&&point.every(value=>Number.isFinite(Number(value))))&&Number(areaBounds[0][0])<Number(areaBounds[1][0])&&Number(areaBounds[0][1])<Number(areaBounds[1][1])
  const destinationBounds=isGoa?GOA_BOUNDS:boundsAreValid?areaBounds:null
  const areaCenter=destinationArea?.center
  const centerIsValid=Array.isArray(areaCenter)&&areaCenter.length===2&&areaCenter.every(value=>Number.isFinite(Number(value)))&&Math.abs(Number(areaCenter[0]))<=180&&Math.abs(Number(areaCenter[1]))<=90
  const mappedAttractions=points.filter(point=>point._kind==='attraction')
  const attractionsCenter=mappedAttractions.length?[mappedAttractions.reduce((sum,point)=>sum+point.longitude,0)/mappedAttractions.length,mappedAttractions.reduce((sum,point)=>sum+point.latitude,0)/mappedAttractions.length]:null
  const destinationCenter=centerIsValid?[Number(areaCenter[0]),Number(areaCenter[1])]:destinationBounds?[(destinationBounds[0][0]+destinationBounds[1][0])/2,(destinationBounds[0][1]+destinationBounds[1][1])/2]:attractionsCenter
  const areaZoom=Number(destinationArea?.zoom)
  const destinationZoom=Number.isFinite(areaZoom)?Math.min(Math.max(areaZoom,6),12):isGoa?8.5:10.5
  const routeAvailable=routeCoordinates.length>1

  useEffect(()=>{
    if(!mapContainer.current)return
    const firstPoint=points.find(point=>point._itineraryStop)||points.find(point=>point._kind==='attraction')||points[0]
    const map=new MapLibreMap({
      container:mapContainer.current,
      style:'https://tiles.openfreemap.org/styles/liberty',
      center:destinationCenter|| (firstPoint?[firstPoint.longitude,firstPoint.latitude]:[78.9629,20.5937]),
      zoom:destinationCenter?destinationZoom:firstPoint?14:4,
      pitch:56,
      bearing:-18,
      maxPitch:72,
      minZoom:2,
      attributionControl:false,
      cooperativeGestures:true,
      antialias:true,
    })
    mapRef.current=map
    map.addControl(new ScaleControl({unit:'metric',maxWidth:100}), 'bottom-left')
    map.on('error',event=>{if(!map.isStyleLoaded())setMapError(event.error?.message||'Map style failed to load.')})
    map.once('load',()=>{
      const styleLayers=map.getStyle().layers||[]
      const firstSymbol=styleLayers.find(layer=>layer.type==='symbol')?.id
      if(map.getSource('openmaptiles')&&!map.getLayer('tripmind-3d-buildings')){
        map.addLayer({
          id:'tripmind-3d-buildings',
          source:'openmaptiles',
          'source-layer':'building',
          type:'fill-extrusion',
          minzoom:13,
          paint:{
            'fill-extrusion-color':['interpolate',['linear'],['coalesce',['get','render_height'],0],0,'#42614d',35,'#83a47f',120,'#c7d7ac'],
            'fill-extrusion-height':['interpolate',['linear'],['zoom'],13,0,16,['coalesce',['get','render_height'],8]],
            'fill-extrusion-base':['coalesce',['get','render_min_height'],0],
            'fill-extrusion-opacity':0.82,
          },
          layout:{visibility:'visible'},
        },firstSymbol)
      }
      map.addSource('tripmind-route',{type:'geojson',data:routeData})
      map.addLayer({id:'tripmind-route-shadow',type:'line',source:'tripmind-route',layout:{'line-cap':'round','line-join':'round'},paint:{'line-color':'#071b21','line-width':12,'line-opacity':0.94}})
      map.addLayer({id:'tripmind-route-line',type:'line',source:'tripmind-route',layout:{'line-cap':'round','line-join':'round'},paint:{'line-color':'#21e6c1','line-width':5.5,'line-opacity':1,'line-blur':0.25}})
      map.addLayer({id:'tripmind-route-highlight',type:'line',source:'tripmind-route',layout:{'line-cap':'round','line-join':'round'},paint:{'line-color':'#eafff8','line-width':1.4,'line-opacity':0.9}})
      setMapError('')
      setMapLoaded(true)
    })
    return ()=>{markersRef.current.forEach(marker=>marker.remove());markersRef.current=[];map.remove();mapRef.current=null}
  },[])

  useEffect(()=>{
    const map=mapRef.current
    if(!mapLoaded||!map)return
    markersRef.current.forEach(marker=>marker.remove())
    markersRef.current=visiblePoints.map(point=>{
      const element=document.createElement('button')
      element.type='button'
      element.className=`trip-map-pin ${point._kind==='hotel'?'is-hotel':point._itineraryStop?'is-itinerary-stop':'is-discovery'}${selectedPoint===point||selectedPoint?._kind===point._kind&&selectedPoint?.id&&selectedPoint.id===point.id?' is-selected':''}`
      element.setAttribute('aria-label',point._itineraryStop?`Show itinerary stop ${point._itineraryStop}, day ${point._itineraryDay}: ${point.name}`:`Show ${point.name} on map`)
      const badge=document.createElement('span')
      badge.textContent=point._kind==='hotel'?'H':point._itineraryStop?String(point._itineraryStop).padStart(2,'0'):'·'
      element.appendChild(badge)
      element.addEventListener('click',()=>{
        setSelectedPoint(point)
        map.flyTo({center:[point.longitude,point.latitude],zoom:15,pitch:is3d?56:0,bearing:is3d?-18:0,duration:900,essential:true})
      })
      return new Marker({element,anchor:'bottom'}).setLngLat([point.longitude,point.latitude]).addTo(map)
    })
    const routeSource=map.getSource('tripmind-route')
    if(routeSource)routeSource.setData(routeData)
    ;['tripmind-route-shadow','tripmind-route-line','tripmind-route-highlight'].forEach(layer=>{if(map.getLayer(layer))map.setLayoutProperty(layer,'visibility',showRoute&&routeAvailable?'visible':'none')})
    if(selectedPoint&&!visiblePoints.some(point=>point===selectedPoint||point._kind===selectedPoint._kind&&point.id&&point.id===selectedPoint.id))setSelectedPoint(null)
  },[mapLoaded,visiblePoints,routeData,showRoute,routeAvailable,selectedPoint,is3d])

  useEffect(()=>{
    const map=mapRef.current
    if(!mapLoaded||!map)return
    map.easeTo({pitch:is3d?56:0,bearing:is3d?-18:0,duration:0})
    if(map.getLayer('tripmind-3d-buildings'))map.setLayoutProperty('tripmind-3d-buildings','visibility',is3d?'visible':'none')
  },[mapLoaded,is3d])

  useEffect(()=>{
    const map=mapRef.current
    if(!mapLoaded||!map)return
    const cameraKey=`${result?.trip_id||destination}:${destinationBounds?'destination-region':'first-stop'}`
    if(fittedTripRef.current===cameraKey)return
    fittedTripRef.current=cameraKey
    if(destinationBounds){
      map.fitBounds(destinationBounds,{padding:{top:90,bottom:100,left:60,right:60},maxZoom:isGoa?9:12,duration:900})
      return
    }
    if(destinationCenter){
      map.flyTo({center:destinationCenter,zoom:destinationZoom,duration:900})
      return
    }
    const focusPoint=points.find(point=>point._itineraryStop)||points.find(point=>point._kind==='attraction')||points[0]
    if(focusPoint)map.flyTo({center:[focusPoint.longitude,focusPoint.latitude],zoom:14,duration:900})
  },[mapLoaded,result?.trip_id,destination,destinationBounds,destinationCenter,destinationZoom,isGoa,points])

  function setMapDimension(enabled){
    setIs3d(enabled)
    const map=mapRef.current
    if(!map)return
    map.easeTo({pitch:enabled?56:0,bearing:enabled?-18:0,duration:900})
    if(map.getLayer('tripmind-3d-buildings'))map.setLayoutProperty('tripmind-3d-buildings','visibility',enabled?'visible':'none')
  }
  function focusMap(){
    const map=mapRef.current
    if(!map)return
    if(destinationBounds){
      map.fitBounds(destinationBounds,{padding:{top:90,bottom:100,left:60,right:60},maxZoom:isGoa?9:12,duration:900})
      return
    }
    if(destinationCenter){
      map.flyTo({center:destinationCenter,zoom:destinationZoom,duration:900})
      return
    }
    const focusPoint=points.find(point=>point._itineraryStop)||points.find(point=>point._kind==='attraction')||points[0]
    if(focusPoint)map.flyTo({center:[focusPoint.longitude,focusPoint.latitude],zoom:14,duration:900})
  }

  return <div className="map-frame">
    <div className="trip-map-shell">
      <div className="trip-map-canvas" ref={mapContainer}/>
      {!mapLoaded&&<div className={`map-loading${mapError?' map-load-error':''}`}>{mapError?<><CircleAlert size={22}/><b>Map could not load</b><small>Check your connection and refresh to retry.</small></>:<><span className="map-loading-orbit"/><b>Building your map</b><small>Loading 3D streets and destination layers</small></>}</div>}
      <div className="map-top-hud">
        <div className="map-destination-badge"><div className="map-brand-mark"><MapPin size={16}/></div><div><small>YOUR DESTINATION</small><strong>{destination}</strong></div><span className="map-live-indicator">{destinationBounds?`${destination.toUpperCase()} REGION`:destinationCenter?'DESTINATION AREA':'3D EXPLORER'}</span></div>
        <div className="map-layer-controls">
          <button type="button" className={showAttractions?'active':''} aria-pressed={showAttractions} onClick={()=>setShowAttractions(value=>!value)}><MapPin size={13}/> Sights</button>
          <button type="button" className={showHotels?'active':''} aria-pressed={showHotels} onClick={()=>setShowHotels(value=>!value)}><Hotel size={13}/> Stays</button>
          <button type="button" className={showRoute?'active':''} aria-pressed={showRoute} disabled={!routeAvailable} onClick={()=>setShowRoute(value=>!value)}><Route size={13}/> Route</button>
        </div>
      </div>
      <div className="map-dimension-switch" role="group" aria-label="Map perspective">
        <button type="button" className={!is3d?'active':''} aria-pressed={!is3d} onClick={()=>setMapDimension(false)}>2D</button>
        <button type="button" className={is3d?'active':''} aria-pressed={is3d} onClick={()=>setMapDimension(true)}><Building2 size={13}/> 3D</button>
      </div>
      <div className="map-action-controls">
        <button type="button" aria-label="Zoom in" onClick={()=>mapRef.current?.zoomIn({duration:350})}><Plus size={16}/></button>
        <button type="button" aria-label="Zoom out" onClick={()=>mapRef.current?.zoomOut({duration:350})}><Minus size={16}/></button>
        <button type="button" aria-label={destinationBounds?`Focus ${destination} region`:'Focus destination area'} title={destinationBounds?`Show the ${destination} region`:destinationCenter?'Show the destination area':'Focus the first mapped itinerary stop'} onClick={focusMap}><RotateCcw size={15}/></button>
      </div>
      {selectedPoint&&<div className="map-place-card">
        <button type="button" className="map-place-close" aria-label="Close place details" onClick={()=>setSelectedPoint(null)}><X size={14}/></button>
        <span className={`map-place-kind ${selectedPoint._kind}`}>{selectedPoint._itineraryStop?`ITINERARY STOP ${String(selectedPoint._itineraryStop).padStart(2,'0')} · DAY ${selectedPoint._itineraryDay} · `:''}{selectedPoint._kind==='hotel'?'STAY':'ATTRACTION'} · {selectedPoint.provider||'Mapped place'}</span>
        <strong>{selectedPoint.name}</strong>
        <small>{selectedPoint.address||selectedPoint.area||selectedPoint.category||'Location details were not returned.'}</small>
        {selectedPoint.price_total!=null&&<b className="map-place-price">{money(selectedPoint.price_total,selectedPoint.currency)}</b>}
      </div>}
      <div className="map-bottom-hud">
        <div className="map-route-summary"><span className="map-route-icon"><Route size={14}/></span><div><b>{routeAvailable?`${result.route.distance_km??'Indicative'} km itinerary route`:'Itinerary stops, on one map'}</b><small>{routeAvailable?`${result.route.duration_minutes??'Indicative'} min indicative drive · follows mapped itinerary stops`:`${itineraryPoints.length} itinerary stops mapped · click a numbered pin`}</small></div></div>
        <div className="map-stop-strip">{mapStopPoints.map((point,index)=><button type="button" key={`${point.id||point.name}-${index}`} onClick={()=>{setSelectedPoint(point);mapRef.current?.flyTo({center:[point.longitude,point.latitude],zoom:15,pitch:is3d?56:0,bearing:is3d?-18:0,duration:900})}}><span>{point._itineraryStop?String(point._itineraryStop).padStart(2,'0'):point._kind==='hotel'?'H':String(index+1).padStart(2,'0')}</span>{point.name}</button>)}</div>
        <div className="map-attribution">© OpenStreetMap contributors · OpenFreeMap</div>
      </div>
    </div>
    <div className="map-legend"><span><i className="legend-pin cyan"/> Numbered itinerary stops</span><span><i className="legend-pin discovery"/> Other discovered places</span><span><i className="legend-pin purple"/> Stays</span><span><i className="legend-route"/> Indicative itinerary route</span><span className="map-legend-note">Drag to explore · scroll to zoom · 3D buildings where mapped</span></div>
  </div>
}

export default function App() {
  const [form,setForm] = useState(initial), [result,setResult] = useState(null), [loading,setLoading] = useState(false), [error,setError] = useState(''), [health,setHealth] = useState(null)
  const [auth,setAuth] = useState(null), [authLoading,setAuthLoading] = useState(true)
  const [events,setEvents] = useState([]), [trips,setTrips] = useState([]), [chat,setChat] = useState([]), [chatInput,setChatInput] = useState(''), [chatLoading,setChatLoading] = useState(false), [activeTab,setActiveTab] = useState('planner')
  const [destinationOptions,setDestinationOptions] = useState([]), [destinationSearchError,setDestinationSearchError] = useState('')
  const update=(key,value)=>setForm(p=>({...p,[key]:value}))
  const itineraryStopNumbers=useMemo(()=>{
    const mappedNames=new Set((result?.attractions||[])
      .filter(place=>place.latitude!=null&&place.longitude!=null&&place.latitude!==''&&place.longitude!==''&&Number.isFinite(Number(place.latitude))&&Number.isFinite(Number(place.longitude))&&Math.abs(Number(place.latitude))<=90&&Math.abs(Number(place.longitude))<=180)
      .map(place=>mapPlaceKey(place.name)).filter(Boolean))
    const numbers=new Map()
    ;(result?.itinerary||[]).forEach(day=>(Array.isArray(day.activities)?day.activities:[]).forEach(activity=>{
      const key=mapPlaceKey(activity.place_name||activity.title)
      if(key&&mappedNames.has(key)&&!numbers.has(key))numbers.set(key,numbers.size+1)
    }))
    return numbers
  },[result?.attractions,result?.itinerary])
  async function loadTrips(){try{const r=await fetch('/api/trips');const d=await r.json();if(!r.ok)throw new Error(d.detail||'Could not load saved trips');setTrips(d.items||[])}catch(e){setError(e.message)}}
  useEffect(()=>{
    fetch('/api/health').then(r=>r.json()).then(setHealth).catch(()=>setHealth({status:'offline'}))
    fetch('/api/auth/me').then(r=>r.json()).then(data=>{setAuth(data);if(!data.required||data.authenticated)loadTrips()}).catch(()=>setAuth({required:false,authenticated:false})).finally(()=>setAuthLoading(false))
  },[])
  useEffect(()=>{
    const query=form.destination.trim()
    if(!query){setDestinationOptions([]);setDestinationSearchError('');return}
    const controller=new AbortController()
    const timer=setTimeout(()=>{
      fetch(`/api/destinations?query=${encodeURIComponent(query)}&limit=30`,{signal:controller.signal})
        .then(response=>{if(!response.ok)throw new Error('Destination search failed');return response.json()})
        .then(data=>{setDestinationOptions(data.items||[]);setDestinationSearchError('')})
        .catch(searchError=>{if(searchError.name!=='AbortError')setDestinationSearchError('Destination suggestions are temporarily unavailable.')})
    },180)
    return ()=>{clearTimeout(timer);controller.abort()}
  },[form.destination])
  async function runPlan(e){
    e?.preventDefault();setLoading(true);setError('');setResult(null);setEvents([]);setChat([])
    const payload={...form,days:Number(form.days),travelers:Number(form.travelers),budget:Number(form.budget),travel_month:Number(form.travel_month),hotel_rooms:Number(form.hotel_rooms),adults:Number(form.adults)}
    try{
      const res=await fetch('/api/trips/plan/stream',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)})
      if(!res.ok){const d=await res.json();throw new Error(d.detail||'Unable to create plan')}
      const reader=res.body.getReader(), decoder=new TextDecoder();let buffer=''
      while(true){const {value,done}=await reader.read();if(done)break;buffer+=decoder.decode(value,{stream:true});const lines=buffer.split('\n');buffer=lines.pop()||'';for(const line of lines){if(!line.trim())continue;const item=JSON.parse(line);if(item.type==='agent_event')setEvents(prev=>[...prev.filter(x=>x.agent!==item.event.agent),item.event]);if(item.type==='complete'){setResult(item.result);setEvents(item.result.agent_events||[]);loadTrips()}if(item.type==='error')throw new Error(item.message)}}
      if(buffer.trim()){const item=JSON.parse(buffer);if(item.type==='complete'){setResult(item.result);setEvents(item.result.agent_events||[]);loadTrips()}else if(item.type==='error')throw new Error(item.message)}
    }catch(err){setError(err.message+'. Check the FastAPI backend, provider credentials and network access.')}finally{setLoading(false)}
  }
  async function openTrip(id){try{const r=await fetch(`/api/trips/${id}`);const d=await r.json();if(!r.ok)throw new Error(d.detail);setResult({...d.result,trip_id:d.id});setForm(p=>({...p,...(d.result.parsed_request||{}),request:d.request,origin:d.origin,destination:d.destination,days:d.days,travelers:d.travelers,budget:d.budget}));setEvents(d.result.agent_events||[]);setActiveTab('planner');setChat([])}catch(e){setError(e.message)}}
  async function signOut(){const response=await fetch('/api/auth/logout',{method:'POST'});if(!response.ok){setError('Could not sign out. Please retry.');return}setAuth({required:true,authenticated:false,user:null});setTrips([]);setResult(null);setChat([])}
  async function sendChat(e){e.preventDefault();if(!chatInput.trim())return;const message=chatInput.trim();const next=[...chat,{role:'user',content:message}];setChat(next);setChatInput('');setChatLoading(true)
    try{const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message,trip_id:result?.trip_id||null,context:result?{parsed_request:result.parsed_request,budget:result.budget,itinerary:result.itinerary,flights:result.flights,flight_provider:result.flight_provider,hotels:result.hotels,hotel_provider:result.hotel_provider,attractions:result.attractions,attraction_provider:result.attraction_provider,route:result.route}: {},history:next.slice(0,-1).slice(-10)})});const d=await r.json();if(!r.ok)throw new Error(d.detail||'Assistant unavailable');if(d.updated_result)setResult(d.updated_result);setChat(prev=>[...prev,{role:'assistant',content:d.reply,source:d.source}])}catch(err){setChat(prev=>[...prev,{role:'assistant',content:err.message}])}finally{setChatLoading(false)}}
  const flightMode=result?.flight_provider?.status
  const pricedHotels=result?.hotels?.filter(h=>h.data_type==='dated_hotel_offer'||h.price_total!=null)||[] 
  if(authLoading)return <div className="auth-screen"><div className="auth-card"><Compass size={28}/><h1>Loading VOYNEXA AI</h1><p>Checking your secure session…</p></div></div>
  if(auth?.required&&!auth.authenticated)return <div className="auth-screen"><div className="auth-card"><div className="brand-icon"><Compass size={22}/></div><div className="eyebrow">TRAVEL INTELLIGENCE</div><h1>Welcome to VOYNEXA AI</h1><p>Sign in securely with Google to plan journeys and access your saved trips.</p><a className="run-btn auth-login" href="/api/auth/login">Continue with Google <ArrowUpRight size={17}/></a><small>Your plans are private to your account.</small></div></div>
  return <div className="app-shell">
    <aside className="sidebar"><div className="brand"><div className="brand-icon"><Compass size={22}/></div><div><b>VOYNEXA<span> AI</span></b><small>TRAVEL INTELLIGENCE</small></div></div>
      <div className="side-label">WORKSPACE</div><button className={`nav ${activeTab==='planner'?'active':''}`} onClick={()=>setActiveTab('planner')}><ChartNoAxesCombined size={17}/> Trip planner</button><button className={`nav ${activeTab==='saved'?'active':''}`} onClick={()=>{setActiveTab('saved');loadTrips()}}><Bookmark size={17}/> Saved trips</button><button className={`nav ${activeTab==='explore'?'active':''}`} onClick={()=>setActiveTab('explore')}><Compass size={17}/> Explore</button><div className="nav static"><Bot size={17}/> Agent network</div>
      <div className="side-label second">SYSTEM</div><div className="system-status"><i/> {health?.status==='offline'?'Backend unavailable':'API status connected'}</div>
      <div className="sidebar-bottom"><div className="avatar">{auth?.user?.name?.slice(0,2).toUpperCase()||'VA'}</div><div><b>{auth?.user?.name||'VOYNEXA AI workspace'}</b><small>{auth?.user?.email||'Local development · v3.0'}</small></div></div>
    </aside>
    <main className="main"><header className="topbar"><div><span className="crumb">Workspace</span><span className="slash">/</span><b>{activeTab==='saved'?'Saved trips':activeTab==='explore'?'Explore destinations':'AI Trip Planner'}</b></div><div className="top-right"><span className="live-dot"/> AI ENGINE {health?.status==='offline'?'OFFLINE':'ONLINE'} <span className="version">AGENTIC 3.0</span>{auth?.authenticated&&<button className="subtle-btn signout-btn" onClick={signOut}>Sign out</button>}</div></header>
      <section className="hero"><div className="eyebrow"><Sparkles size={14}/> {activeTab==='explore'?'DESTINATION DISCOVERY':'MULTI-AGENT TRAVEL INTELLIGENCE'}</div><h1>{activeTab==='explore'?<>Find places worth <em>the journey.</em></>:<>Your journey, <em>intelligently</em> planned.</>}</h1><p>{activeTab==='explore'?'Search destinations for signature highlights and mapped place discoveries.':'One request. Six specialist agents. Live provider data, mapped destinations and a travel plan built around you.'}</p></section>
      {activeTab==='saved'?<section className="panel saved-panel"><div className="panel-head"><div><span className="step">01</span><div><h2>Your saved journeys</h2><p>Open a previously generated travel intelligence report.</p></div></div><button className="subtle-btn" onClick={loadTrips}><RefreshCw size={14}/> Refresh</button></div>{trips.length?trips.map(t=><button className="saved-trip" key={t.id} onClick={()=>openTrip(t.id)}><div className="saved-trip-icon"><Bookmark size={17}/></div><div><b>{t.origin} → {t.destination}</b><small>{t.days} days · {t.travelers} travelers · {new Date(t.created_at+'Z').toLocaleString()}</small></div><span>{money(t.budget)} budget <ArrowUpRight size={14}/></span></button>):<div className="empty-trace">No saved trips yet. Generate a plan to save it here.</div>}</section>:activeTab==='explore'?<Explore onUseDestination={destination=>{setForm(current=>({...current,destination,request:`Plan a trip to ${destination} focusing on its best-known highlights`}));setActiveTab('planner')}}/>:<>
      <div className="workspace-grid">
        <section className="panel request-panel"><div className="panel-head"><div><span className="step">01</span><div><h2>Plan your journey</h2><p>Tell the agents where you want to go.</p></div></div><span className="secure"><ShieldCheck size={13}/> VALIDATED INPUT</span></div>
          <form onSubmit={runPlan}><label>YOUR TRAVEL REQUEST</label><textarea value={form.request} onChange={e=>update('request',e.target.value)} rows="3" required/><div className="field-grid">
            <div><label>FROM</label><input value={form.origin} onChange={e=>update('origin',e.target.value)} required/></div><div className="destination-field"><label htmlFor="trip-destination">DESTINATION</label><input id="trip-destination" list="trip-destination-options" value={form.destination} onChange={e=>update('destination',e.target.value)} placeholder="Search a city or country" autoComplete="off" required/><datalist id="trip-destination-options">{destinationOptions.map(option=><option key={option.destination} value={option.destination} label={option.highlights.join(' · ')}/>)}</datalist><small className={destinationSearchError?'error-text':''}>{destinationSearchError||'Search 30+ curated destinations in India and worldwide.'}</small></div>
            <div><label>DEPARTURE DATE</label><input type="date" value={form.departure_date} min={dateString(new Date())} onChange={e=>update('departure_date',e.target.value)} required/></div><div><label>DURATION · DAYS</label><input type="number" min="1" max="30" value={form.days} onChange={e=>update('days',e.target.value)}/></div>
            <div><label>TRAVELERS</label><input type="number" min="1" max="9" value={form.travelers} onChange={e=>update('travelers',e.target.value)}/></div><div><label>TOTAL BUDGET · INR</label><input type="number" min="1" value={form.budget} onChange={e=>update('budget',e.target.value)}/></div>
            <div><label>HOTEL ROOMS</label><input type="number" min="1" max="9" value={form.hotel_rooms} onChange={e=>update('hotel_rooms',e.target.value)}/></div><div><label>FLIGHT CABIN</label><select value={form.cabin_class} onChange={e=>update('cabin_class',e.target.value)}><option value="economy">Economy</option><option value="premium_economy">Premium economy</option><option value="business">Business</option><option value="first">First</option></select></div>
          </div><button className="run-btn" disabled={loading}>{loading?<><LoaderCircle className="spin" size={17}/> Agents working...</>:<><Sparkles size={17}/> Run agent workflow <ArrowUpRight size={17}/></>}</button>{error&&<div className="error">{error}</div>}</form>
          <div className="prompt-hint"><span>TRY A PROMPT</span><button type="button" onClick={()=>setForm({...initial,request:'Plan a 3-day budget trip from Hyderabad to Mumbai for 1 traveler under ₹18,000',destination:'Mumbai',days:3,travelers:1,budget:18000})}>Mumbai weekend ↗</button><button type="button" onClick={()=>setForm({...initial,request:'Plan a 5-day family trip from Hyderabad to Goa for 4 people under ₹55,000',travelers:4,budget:55000})}>Family getaway ↗</button></div>
        </section>
        <section className="panel agents-panel"><div className="panel-head"><div><span className="step">02</span><div><h2>Agent network</h2><p>Specialists collaborating through shared state.</p></div></div><span className="agent-count">06 AGENTS</span></div>
          <div className="orchestrator"><div className="orch-icon"><BrainCircuit size={22}/></div><div><b>LANGGRAPH ORCHESTRATOR</b><small>Graph-based task routing & shared state</small></div><span className="pulse"/></div>
          <div className="agent-list">{agents.map(([name,desc,Icon])=>{const ev=events.find(x=>x.agent===name);return <div className={'agent-row '+(ev?'done':'')} key={name}><div className="agent-icon"><Icon size={16}/></div><div className="agent-copy"><b>{name}</b><small>{desc}</small></div><span className={'agent-state '+(ev?.status==='completed'?'complete':'')}>{loading?(ev?.status?.toUpperCase()||'QUEUED'):ev?.status?.toUpperCase()||'STANDBY'}</span></div>})}</div><div className="network-foot"><span><i className="key-dot"/> Six specialist agents</span><span><i className="key-dot blue"/> Destination enrichment node</span></div>
        </section>
      </div>
      <section className="panel workflow-panel"><div className="panel-head"><div><span className="step">03</span><div><h2>Live workflow events</h2><p>Streaming execution trace from LangGraph.</p></div></div><span className="trace-label"><span className="live-dot"/> {loading?'EXECUTING':result?'WORKFLOW COMPLETE':'AWAITING REQUEST'}</span></div>
        {loading&&!events.length?<div className="empty-trace"><LoaderCircle className="spin"/> Running specialist nodes...</div>:events.length?<div className="event-list">{events.map((ev,i)=><div className="event" key={`${ev.agent}-${i}`}><div className="event-mark">{ev.status==='warning'?<CircleAlert size={16}/>:<CheckCircle2 size={16}/>}</div><div><b>{ev.agent}</b><p>{ev.message}</p></div><time>{ev.duration_ms!=null?`${ev.duration_ms} ms · `:''}{ev.status.toUpperCase()}</time></div>)}</div>:<div className="empty-trace"><Clock3 size={18}/> Your agent execution trace will appear here after you run a plan.</div>}
      </section>
      {result&&<section className="results"><div className="result-heading"><div><div className="eyebrow"><CheckCircle2 size={14}/> INTELLIGENCE REPORT · TRIP #{result.trip_id}</div><h2>{result.parsed_request?.origin||form.origin} <span>→</span> {result.parsed_request?.destination||form.destination}</h2><p>{result.parsed_request?.departure_date||form.departure_date} · {result.parsed_request?.days||form.days} days · {result.parsed_request?.travelers||form.travelers} travelers</p></div><div className="report-actions"><div className="report-status">PLAN GENERATED</div><a className="subtle-btn" href={`/api/trips/${result.trip_id}/pdf`}><Download size={14}/> Export PDF</a></div></div>
        <div className="metric-grid"><div className="metric"><span>PROVIDER QUOTES + ALLOWANCES</span><b>{money(result.budget?.estimated_total)}</b><small className={result.budget?.within_budget?'good':'warn'}>{result.budget?.budget_status?.replaceAll('_',' ')||'Budget incomplete'}</small></div>
          <div className="metric"><span>LOWEST ROUND-TRIP FARE · GROUP TOTAL</span><b>{flightPrice(result.flights?.[0])}</b><small>{flightPriceDetails(result.flights?.[0])}</small></div>
          <div className="metric"><span>DATED HOTEL OFFERS</span><b>{pricedHotels.length}</b><small>{result.hotels?.length||0} total accommodation records</small></div>
          <div className="metric"><span>DESTINATION PLACES</span><b>{result.attractions?.length||0}</b><small>Mapped attractions · discovery data</small></div></div>
        <div className="panel result-card map-card"><div className="panel-head"><div><h3><MapPin size={17}/> Interactive 3D destination map</h3><p>Tilt, explore destination highlights, and toggle stays or the indicative route.</p></div><span className="agent-count">{result.route?.status==='routed'?'ROUTE READY':'MAP DATA'}</span></div><TripMap result={result}/></div>
        <div className="result-columns"><div className="panel result-card"><h3><Plane size={17}/> Flight intelligence</h3>{result.flights?.length?result.flights.map(f=><div className="option" key={f.id}><div><b>{f.airline}</b><small>{f.departure||'Time unavailable'} · {f.stops===0?'Non-stop':`${f.stops} stop(s)`} · {f.inventory_type}</small><small>{f.expires_at?`Offer expires ${f.expires_at}`:'Revalidate before travel'}</small></div><strong>{flightPrice(f)}<small>{flightPriceDetails(f)}</small></strong></div>):<p className="empty-note">No Duffel offers returned. {result.flight_provider?.message||'Check token, environment, route and date.'}</p>}<p className="source-note">Provider: Duffel · {result.flight_provider?.status||'not available'}{result.flight_provider?.destination_airport_name?` · arrival: ${result.flight_provider.destination_airport_name}`:''}. {result.flight_provider?.message||''} {flightMode==='sandbox'?'Sandbox prices are test data and may not resemble real fares. Configure live Duffel access for current market prices.':''}</p></div>
          <div className="panel result-card"><h3><Hotel size={17}/> Hotel prices and discovery</h3>{result.hotels?.length?result.hotels.slice(0,18).map(h=><div className="option" key={h.id}><div><b>{h.name}</b><small>{h.category} · {h.address||h.area||'Location'} · {h.provider}</small>{h.rating&&<small><Star size={10} fill="currentColor"/> {h.rating} rating</small>}</div><strong>{h.price_total?money(h.price_total,h.currency):h.website?<a href={h.website} target="_blank" rel="noreferrer">Website <ExternalLink size={12}/></a>:'Discovery only'}<small>{h.price_total?`${h.check_in} → ${h.check_out}`:'No verified room rate'}</small></strong></div>):<p className="empty-note">No accommodation place records returned. {result.hotel_provider?.message||'Check provider access.'}</p>}<p className="source-note">Dated offers: {pricedHotels.length}. Property listings without an offer do not imply room availability.</p></div></div>
        <div className="panel itinerary-card">
          <div className="panel-head"><div><h3><CalendarDays size={17}/> Advanced day-by-day itinerary</h3><p>Named signature highlights distributed across your selected days; no repeated places or generic filler.</p></div><span className="agent-count">{result.itinerary?.length||0} DAYS</span></div>
          {result.itinerary_source?.highlights_total!=null&&<p className={`source-note ${result.itinerary_source.coverage_complete?'good':'warn'}`}>{result.itinerary_source.highlights_scheduled}/{result.itinerary_source.highlights_total} curated signature highlights scheduled{result.itinerary_source.highlights_not_scheduled?.length?` · Not included for this trip length: ${result.itinerary_source.highlights_not_scheduled.join(', ')}`:''}</p>}
          <div className="days">{result.itinerary?.map(day=><div className="day" key={day.day}><span>DAY {day.day}</span><div><b>{day.title}</b>{Array.isArray(day.activities)?day.activities.map((a,i)=>{
            const stopNumber=itineraryStopNumbers.get(mapPlaceKey(a.place_name||a.title))
            return <div className="activity" key={i}><time>{a.time}</time>{stopNumber&&<span className="activity-map-number">MAP {String(stopNumber).padStart(2,'0')}</span>}<strong>{a.title}</strong><p>{a.description}</p>{a.estimated_cost_inr!=null&&<small>Planning estimate: {money(a.estimated_cost_inr)}</small>}</div>
          }):<p>{day.activities}</p>}<small className="source-note">{day.notes}</small></div></div>)}</div>
          <small className="source-note">Itinerary source: {result.itinerary_source?.source||'planning agent'} · MAP numbers match numbered itinerary pins when mapped coordinates are available.</small>
        </div>
        <div className="result-columns"><div className="panel result-card"><h3><Wallet size={17}/> Smart budget optimizer</h3>{[['Live flight quote',result.budget.flight],['Dated hotel offer',result.budget.hotel],['Local transport allowance',result.budget.local_transport_planning_allowance],['Food allowance',result.budget.food_planning_allowance],['Contingency allowance',result.budget.contingency_planning_allowance]].map(([k,v])=><div className="budget-line" key={k}><span>{k}</span><b>{money(v)}</b></div>)}<div className="budget-total"><span>Provider quotes + allowances</span><b>{money(result.budget.estimated_total)}</b></div><p className="source-note">{result.budget.notes?.join(' ')}</p>{result.budget.missing_quotes?.map(x=><p className="missing-quote" key={x}><CircleAlert size={12}/>{x}</p>)}</div>
          <div className="panel result-card"><h3><Sparkles size={17}/> Agent recommendations</h3>{result.recommendations?.map((r,i)=><div className="recommendation" key={i}><b>{r.title}</b><p>{r.detail}</p><small>{r.reason}</small></div>)}</div></div>
        <section className="panel chat-panel"><div className="panel-head"><div><span className="step">04</span><div><h2><MessageCircle size={16}/> Conversational travel assistant</h2><p>Ask follow-up questions about this trip, budget, hotels or itinerary.</p></div></div><span className="agent-count">{health?.ai_provider&&health.ai_provider!=='none'?`${health.ai_provider.toUpperCase()} CONNECTED`:'AI NOT CONFIGURED'}</span></div><div className="chat-messages">{chat.length?chat.map((m,i)=><div className={`chat-bubble ${m.role}`} key={i}><b>{m.role==='user'?'You':'VOYNEXA AI'}</b>{m.role==='assistant'?<div className="chat-markdown"><ReactMarkdown>{m.content}</ReactMarkdown></div>:<p>{m.content}</p>}</div>):<div className="chat-empty">Try “Make day 2 more relaxed”, “What costs are still missing?” or “Suggest a cheaper itinerary”.</div>}</div><form className="chat-form" onSubmit={sendChat}><input value={chatInput} onChange={e=>setChatInput(e.target.value)} placeholder="Ask VOYNEXA AI about your journey..."/><button disabled={chatLoading||!chatInput.trim()}><Send size={15}/>{chatLoading?'Thinking':'Send'}</button></form></section>
        <div className="disclaimer"><ShieldCheck size={16}/><div><strong>Travel Data &amp; Usage Disclaimer</strong><span>{travelDisclaimer}</span></div></div>
      </section>}
      </>}
      <footer>VOYNEXA AI <span>·</span> AGENTIC TRAVEL INTELLIGENCE <span>·</span> SEARCH-ONLY PORTFOLIO PROJECT</footer>
    </main></div>
}
