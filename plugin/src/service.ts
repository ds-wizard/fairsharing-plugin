import { getApiUrlAndToken, requestJson } from '@ds-wizard/plugin-sdk/requests'
import { z } from 'zod'

import { IntegrationSettingsData } from './data/integration-settings-data'

const PolicyRefSchema = z.object({
    id: z.number(),
    name: z.string().nullish(),
})

export const RecordSchema = z.object({
    id: z.number(),
    name: z.string(),
    abbreviation: z.string().nullish(),
    homepage: z.string().nullish(),
    doi: z.string().nullish(),
    registry: z.string().nullish(),
    type: z.string().nullish(),
    status: z.string().nullish(),
    description: z.string().nullish(),
    recommendedBy: z.array(PolicyRefSchema).default([]),
})

export type FairsharingRecord = z.infer<typeof RecordSchema>

const ComplianceSchema = z.array(
    z.object({
        policy: RecordSchema.omit({ recommendedBy: true }),
        records: z.array(
            RecordSchema.omit({ recommendedBy: true }).extend({
                chosen: z.boolean(),
            }),
        ),
    }),
)

export type Compliance = z.infer<typeof ComplianceSchema>

// The service reads the project as the signed-in user, with their token
function projectContext(projectUuid: string) {
    const { apiUrl, token } = getApiUrlAndToken()
    return { wizardApiUrl: apiUrl, projectUuid, userToken: token ?? '' }
}

function post<TSchema extends z.ZodTypeAny>(path: string, body: unknown, schema: TSchema) {
    return requestJson(`${__API_URL__}${path}`, schema, { method: 'POST', body })
}

export function searchRecords(projectUuid: string, settings: IntegrationSettingsData, q: string) {
    return post(
        '/search',
        { ...projectContext(projectUuid), ...settings, q },
        z.array(RecordSchema),
    )
}

export function checkCompliance(projectUuid: string) {
    return post('/compliance', projectContext(projectUuid), ComplianceSchema)
}

export function recordUrl(record: { id: number; doi?: string | null }) {
    return record.doi ? `https://doi.org/${record.doi}` : `https://fairsharing.org/${record.id}`
}

export function recordTitle(record: { name: string; abbreviation?: string | null }) {
    return record.abbreviation ? `${record.name} (${record.abbreviation})` : record.name
}
