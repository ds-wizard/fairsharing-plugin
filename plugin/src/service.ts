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

const ConnectionTestSchema = z.object({
    status: z.enum(['ok', 'rejected', 'unavailable', 'unreadable', 'noKey', 'noEncryption']),
    encryptedKey: z.string().nullish(),
})

export type ConnectionTest = z.infer<typeof ConnectionTestSchema>

// The service calls the wizard as the signed-in user, with their token
function wizardContext(encryptedKey: string) {
    const { apiUrl, token } = getApiUrlAndToken()
    return { wizardApiUrl: apiUrl, userToken: token ?? '', encryptedKey }
}

function post<TSchema extends z.ZodTypeAny>(path: string, body: unknown, schema: TSchema) {
    return requestJson(`${__API_URL__}${path}`, schema, { method: 'POST', body })
}

export function searchRecords(
    projectUuid: string,
    encryptedKey: string,
    integrationSettings: IntegrationSettingsData,
    q: string,
) {
    return post(
        '/search',
        { ...wizardContext(encryptedKey), projectUuid, ...integrationSettings, q },
        z.array(RecordSchema),
    )
}

export function checkCompliance(projectUuid: string, encryptedKey: string) {
    return post('/compliance', { ...wizardContext(encryptedKey), projectUuid }, ComplianceSchema)
}

// Without a new key, tests the saved one
export function testConnection(newKey: string, encryptedKey: string) {
    return post(
        '/connection-test',
        { ...wizardContext(encryptedKey), newKey },
        ConnectionTestSchema,
    )
}

export function recordUrl(record: { id: number; doi?: string | null }) {
    return record.doi ? `https://doi.org/${record.doi}` : `https://fairsharing.org/${record.id}`
}

export function recordTitle(record: { name: string; abbreviation?: string | null }) {
    return record.abbreviation ? `${record.name} (${record.abbreviation})` : record.name
}
