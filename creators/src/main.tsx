import {createRoot} from 'react-dom/client'
import './app/globals.css'
import Home from './app/page'
import Studio from './app/studio'
import './signin.css'
createRoot(document.getElementById('root')!).render(location.pathname.startsWith('/cabinet')?<Studio/>:<Home/>)
