import { ProjectActionComponentProps } from '@ds-wizard/plugin-sdk/elements'
import { AsyncBlock } from '@ds-wizard/plugin-sdk/ui/AsyncBlock'
import { Badge } from '@ds-wizard/plugin-sdk/ui/Badge'
import { Button } from '@ds-wizard/plugin-sdk/ui/Button'
import { DialogBody, DialogFooter, DialogHeader } from '@ds-wizard/plugin-sdk/ui/Dialog'
import { EmptyState } from '@ds-wizard/plugin-sdk/ui/EmptyState'
import { Stack } from '@ds-wizard/plugin-sdk/ui/Layout'
import { Link } from '@ds-wizard/plugin-sdk/ui/Link'
import { List, ListItem } from '@ds-wizard/plugin-sdk/ui/ListItem'
import { Muted, Subtitle } from '@ds-wizard/plugin-sdk/ui/Text'
import { useEffect, useState } from 'react'

import { SettingsData } from '../data/settings-data'
import { checkCompliance, Compliance, recordTitle, recordUrl } from '../service'

export function ComplianceAction({
    project,
    settings: { encryptedKey },
    onActionClose,
}: ProjectActionComponentProps<SettingsData, null>) {
    const [result, setResult] = useState<Compliance | null>(null)
    const [error, setError] = useState<string | undefined>()

    useEffect(() => {
        if (!project) return
        checkCompliance(project.uuid, encryptedKey)
            .then(setResult)
            .catch(() => setError('The compliance check is not available.'))
    }, [project, encryptedKey])

    return (
        <>
            <DialogHeader title="FAIRsharing policy compliance" />
            <DialogBody>
                <AsyncBlock loading={!result && !error} error={error}>
                    {result?.length === 0 ? (
                        <EmptyState
                            title="No policies chosen"
                            description="Choose FAIRsharing policies in the questionnaire to check what they recommend."
                        />
                    ) : (
                        <Stack loose>
                            {result?.map(({ policy, records }) => (
                                <Stack key={policy.id}>
                                    <Subtitle>
                                        <Link href={recordUrl(policy)} external>
                                            {recordTitle(policy)}
                                        </Link>
                                    </Subtitle>
                                    <Muted>
                                        {records.filter((r) => r.chosen).length} of {records.length}{' '}
                                        recommended records are in the project.
                                    </Muted>
                                    <List>
                                        {records.map((record) => (
                                            <ListItem
                                                key={record.id}
                                                title={
                                                    <Link href={recordUrl(record)} external>
                                                        {recordTitle(record)}
                                                    </Link>
                                                }
                                                fragments={[
                                                    <Badge key="registry">
                                                        {record.registry ?? '?'}
                                                    </Badge>,
                                                    <Badge
                                                        key="chosen"
                                                        tone={record.chosen ? 'success' : 'neutral'}
                                                    >
                                                        {record.chosen
                                                            ? 'In the project'
                                                            : 'Not chosen'}
                                                    </Badge>,
                                                ]}
                                            />
                                        ))}
                                    </List>
                                </Stack>
                            ))}
                        </Stack>
                    )}
                </AsyncBlock>
            </DialogBody>
            <DialogFooter>
                <Button variant="secondary" onClick={onActionClose}>
                    Close
                </Button>
            </DialogFooter>
        </>
    )
}
