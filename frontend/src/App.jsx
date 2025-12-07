import LeadTable from './components/LeadTable'
import { Container, Heading, Flex } from '@radix-ui/themes'

function App() {
  return (
    <Container size="4" className="p-4">
      <Flex direction="column" gap="4">
        <Heading>AI Lead Qualifier Agent</Heading>
        <LeadTable />
      </Flex>
    </Container>
  )
}

export default App
