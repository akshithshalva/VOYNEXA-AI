import { useState } from 'react'
import { ArrowUpRight, ChevronDown, Compass, ExternalLink, LoaderCircle, MapPin, Search, Sparkles } from 'lucide-react'
import './explore.css'
import './explore-details.css'

const pageSize = 40
const exampleDestinations = ['Goa', 'Paris', 'Tokyo', 'New York', 'Cape Town', 'Sydney']

export default function Explore({ onUseDestination }) {
  const [query, setQuery] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [loadingMore, setLoadingMore] = useState(false)
  const [error, setError] = useState('')

  async function searchDestination(destination) {
    const searchTerm = destination.trim()
    if (searchTerm.length < 2) {
      setError('Enter a destination with at least two characters.')
      return
    }

    setQuery(searchTerm)
    setLoading(true)
    setError('')
    setResult(null)
    try {
      const response = await fetch(`/api/explore?destination=${encodeURIComponent(searchTerm)}&limit=${pageSize}`)
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Destination search failed.')
      setResult(data)
    } catch (searchError) {
      setError(searchError instanceof Error ? searchError.message : 'Destination search failed.')
    } finally {
      setLoading(false)
    }
  }

  async function loadMorePlaces() {
    if (!result?.has_more || loadingMore) return
    setLoadingMore(true)
    setError('')
    try {
      const params = new URLSearchParams({
        destination: result.destination,
        limit: String(pageSize),
        offset: String(result.next_offset),
      })
      const response = await fetch(`/api/explore?${params}`)
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Could not load more places.')
      setResult(previous => {
        if (!previous) return data
        const existing = new Set(previous.places.map(place => place.id))
        const newPlaces = data.places.filter(place => !existing.has(place.id))
        return {
          ...previous,
          places: [...previous.places, ...newPlaces],
          has_more: data.has_more,
          next_offset: data.next_offset,
          provider: {
            ...previous.provider,
            ...data.provider,
            providers: [...new Set([...(previous.provider?.providers || []), ...(data.provider?.providers || [])])],
            errors: [...new Set([...(previous.provider?.errors || []), ...(data.provider?.errors || [])])],
          },
        }
      })
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : 'Could not load more places.')
    } finally {
      setLoadingMore(false)
    }
  }

  const namedPlaces = (result?.places || []).filter(place => place.name && place.name !== 'Unnamed place')

  return <section className="explore-module">
    <div className="panel explore-search-panel">
      <div className="explore-intro">
        <div className="explore-icon"><Compass size={21}/></div>
        <div>
          <span className="eyebrow"><Sparkles size={13}/> DESTINATION DISCOVERY</span>
          <h2>Find the places that make a destination special.</h2>
          <p>Search any city, region, or country for ranked highlights and detailed mapped place records.</p>
        </div>
      </div>
      <form className="explore-search" onSubmit={event => { event.preventDefault(); searchDestination(query) }}>
        <label className="sr-only" htmlFor="explore-destination">Destination</label>
        <MapPin size={17}/>
        <input id="explore-destination" value={query} onChange={event => setQuery(event.target.value)} placeholder="Try Goa, Jaipur or Mumbai" autoComplete="off"/>
        <button type="submit" disabled={loading}>{loading ? <LoaderCircle className="spin" size={16}/> : <Search size={16}/>} {loading ? 'Searching' : 'Explore'}</button>
      </form>
      <div className="explore-examples"><span>QUICK SEARCH</span>{exampleDestinations.map(destination =>
        <button type="button" key={destination} onClick={() => searchDestination(destination)} disabled={loading}>{destination}</button>
      )}</div>
      {error && <div className="error">{error}</div>}
    </div>

    {loading && <div className="empty-trace explore-loading"><LoaderCircle className="spin" size={18}/> Finding destination highlights and mapped places…</div>}

    {result && <div className="explore-results">
      <div className="explore-results-heading">
        <div><span className="eyebrow">EXPLORE</span><h2>{result.destination}</h2><p>{result.provider?.coverage?.join(' · ') || 'Destination place search'} · {namedPlaces.length} named places loaded. Coverage varies by provider and region.</p></div>
        <button className="subtle-btn" onClick={() => onUseDestination(result.destination)}>Use in Trip Planner <ArrowUpRight size={14}/></button>
      </div>

      {result.top_picks?.length > 0 ? <section className="panel explore-section">
        <div className="panel-head"><div><div><h3><Sparkles size={16}/> Top picks for exploring</h3><p>{result.recommendation_basis}. Picks are not popularity ratings.</p></div></div><span className="agent-count">{result.top_picks.length} PICKS</span></div>
        <div className="explore-card-grid">
          {result.top_picks.map(highlight => <article className="explore-place-card highlight-card" key={`${highlight.area || highlight.city || ''}-${highlight.name}`}>
            <span className="explore-place-icon"><MapPin size={16}/></span>
            <div><span className="explore-tag">{highlight.category} · {highlight.provider || 'CURATED'}</span><h4>{highlight.name}</h4><p>{highlight.area || [highlight.city,highlight.state,highlight.country].filter(Boolean).join(', ') || highlight.address}</p><small>{highlight.recommendation_reason}</small></div>
          </article>)}
        </div>
      </section> : <div className="empty-trace">No high-confidence attraction categories were returned for top picks. Browse the provider results below.</div>}

      <details className="panel explore-section explore-provider-section" open={!result.top_picks?.length}>
        <summary className="explore-provider-summary">
          <div><h3><Compass size={16}/> All mapped place results</h3><p>Provider records with available contact, location, and access details.</p></div>
          <span className="agent-count">{namedPlaces.length} PLACES</span><ChevronDown className="explore-chevron" size={16}/>
        </summary>
        {namedPlaces.length ? <div className="explore-card-grid">
          {namedPlaces.map(place => <article className="explore-place-card" key={place.id || `${place.name}-${place.latitude}-${place.longitude}`}>
            <span className="explore-place-icon"><MapPin size={16}/></span>
            <div><span className="explore-tag">{place.category || 'Place'} · {place.provider || 'Discovery'}</span><h4>{place.name}</h4><p>{place.address || 'Address not returned by provider.'}</p>
              {place.website && <a href={place.website} target="_blank" rel="noreferrer">Visit website <ExternalLink size={12}/></a>}
              <details className="explore-place-details"><summary>More details</summary>
                <dl>
                  {place.description && <><dt>Description</dt><dd>{place.description}</dd></>}
                  {place.categories?.length > 0 && <><dt>Categories</dt><dd>{place.categories.join(', ')}</dd></>}
                  {place.opening_hours && <><dt>Opening hours</dt><dd>{place.opening_hours}</dd></>}
                  {place.phone && <><dt>Phone</dt><dd><a href={`tel:${place.phone}`}>{place.phone}</a></dd></>}
                  {place.email && <><dt>Email</dt><dd><a href={`mailto:${place.email}`}>{place.email}</a></dd></>}
                  {[place.city,place.state,place.country,place.postcode].some(Boolean) && <><dt>Area</dt><dd>{[place.city,place.state,place.country,place.postcode].filter(Boolean).join(', ')}</dd></>}
                  {place.latitude != null && place.longitude != null && <><dt>Coordinates</dt><dd>{Number(place.latitude).toFixed(5)}, {Number(place.longitude).toFixed(5)}</dd></>}
                  {place.distance_meters != null && <><dt>Provider-reported distance</dt><dd>{Number(place.distance_meters).toLocaleString()} m</dd></>}
                </dl>
              </details>
            </div>
          </article>)}
        </div> : <div className="empty-trace">No named mapped places were returned for this search.</div>}
        {result.has_more && <button className="subtle-btn explore-load-more" onClick={loadMorePlaces} disabled={loadingMore}>{loadingMore ? <LoaderCircle className="spin" size={14}/> : <Search size={14}/>} {loadingMore ? 'Loading places…' : 'Load more places'}</button>}
        <div className="explore-source">
          <b>{result.provider?.providers?.length ? result.provider.providers.join(' · ') : 'No place provider returned results'}</b>
          {result.provider?.coverage?.length > 0 && <span>Coverage: {result.provider.coverage.join(' · ')}</span>}
          <span>{result.provider?.message || 'Place discovery is currently unavailable.'}</span>
          {result.provider?.errors?.map((providerError, index) => <small key={`${index}-${providerError}`}>{providerError}</small>)}
        </div>
      </details>
    </div>}
  </section>
}
