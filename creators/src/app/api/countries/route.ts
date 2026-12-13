import {getDb} from '../../../runtime'
import {regions} from '../../../db/schema'
import {availableCountries} from '../../countries'

export const dynamic='force-dynamic'
export async function GET(){
 const rules=await getDb().select().from(regions)
 return Response.json(availableCountries(rules),{headers:{'Cache-Control':'no-store'}})
}
